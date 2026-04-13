"""Click CLI entry point for protocol-to-ecrf.

Sub-commands:
    parse   — parse a protocol and emit ODM + REDCap + JSON outputs
    diff    — diff two protocol versions (US-015)
    version — print the package version
"""

from __future__ import annotations

import sys
from hashlib import blake2b
from pathlib import Path

import click

from protocol_to_ecrf.emitters.json_intermediate import emit_json
from protocol_to_ecrf.emitters.odm import emit_odm
from protocol_to_ecrf.emitters.redcap import emit_redcap
from protocol_to_ecrf.models.schemas import (
    ExtractionResult,
    FormDefinition,
    StudyMetadata,
)
from protocol_to_ecrf.parsers.extractor import RuleBasedExtractor
from protocol_to_ecrf.parsers.sections import detect_sections
from protocol_to_ecrf.parsers.text import extract_text
from protocol_to_ecrf.parsers.visit_schedule import parse_visit_schedule
from protocol_to_ecrf.terminology.matcher import CodelistMatcher, load_catalogue
from protocol_to_ecrf.utils.constants import SAFETY_BANNER
from protocol_to_ecrf.validators.diff import diff_protocols, render_diff_markdown
from protocol_to_ecrf.validators.roundtrip import validate_odm, validate_redcap

__version__ = "0.1.0"


def _print_banner(quiet: bool) -> None:
    if not quiet:
        click.echo(SAFETY_BANNER, err=True)
        click.echo("", err=True)


def _derive_study(input_path: Path) -> StudyMetadata:
    stem = input_path.stem
    digest = blake2b(stem.encode("utf-8"), digest_size=4).hexdigest().upper()
    return StudyMetadata(
        study_oid=f"S.{digest}",
        short_title=stem.replace("_", " ").title(),
        protocol_id=stem,
        version="1.0",
    )


def run_parse(
    input_path: Path,
    out_dir: Path,
    formats: list[str],
) -> tuple[int, ExtractionResult]:
    """Core parse routine used by the CLI parse command and diff command.

    Returns (exit_code, ExtractionResult).
    """
    pages = extract_text(input_path)
    sections = detect_sections(pages)
    rule_fields = RuleBasedExtractor().extract(sections)

    # Codelist binding.
    matcher = CodelistMatcher()
    bound_fields = []
    for field in rule_fields:
        codelist = matcher.match(field.label, enum_candidates=None)
        if codelist is not None:
            bound_fields.append(field.model_copy(update={"codelist_oid": codelist.oid}))
        else:
            bound_fields.append(field)

    # Visit schedule.
    visit_section = next((s for s in sections if s.name == "visit_schedule"), None)
    visit_schedule = parse_visit_schedule(visit_section, pages=pages, source_path=input_path)

    study = _derive_study(input_path)
    form = FormDefinition(
        oid=f"F.{study.study_oid}", name="Protocol-derived form", fields=bound_fields
    )

    result = ExtractionResult(
        study=study,
        forms=[form],
        eligibility=[],
        visit_schedule=visit_schedule,
    )

    out_dir.mkdir(parents=True, exist_ok=True)

    catalogue = load_catalogue()
    referenced_oids = {f.codelist_oid for f in bound_fields if f.codelist_oid}
    referenced_codelists = [cl for cl in catalogue.codelists if cl.oid in referenced_oids]

    odm_bytes = None
    redcap_bytes = None

    if "odm" in formats:
        odm_bytes = emit_odm(
            form=form, fields=bound_fields, codelists=referenced_codelists, study=study
        )
        (out_dir / "study.xml").write_bytes(odm_bytes)
    if "redcap" in formats:
        redcap_bytes = emit_redcap(form=form, fields=bound_fields, codelists=referenced_codelists)
        (out_dir / "redcap_dict.csv").write_bytes(redcap_bytes)
    if "json" in formats:
        (out_dir / "extracted.json").write_bytes(emit_json(result))

    # Round-trip validation on whichever formats we emitted.
    failures: list[str] = []
    if odm_bytes is not None:
        report = validate_odm(odm_bytes, source_fields=bound_fields)
        if not report.passed:
            failures.append(f"ODM: {report.error_messages + report.missing_fields}")
    if redcap_bytes is not None:
        report = validate_redcap(redcap_bytes, source_fields=bound_fields)
        if not report.passed:
            failures.append(f"REDCap: {report.error_messages}")

    if failures:
        click.echo("Round-trip validation FAILED:", err=True)
        for line in failures:
            click.echo("  - " + line, err=True)
        return 2, result

    click.echo(
        f"Parsed {input_path.name} -> {len(bound_fields)} fields "
        f"(low-confidence: {sum(1 for f in bound_fields if f.needs_human_review)})"
    )
    click.echo(f"Output written to {out_dir}")
    return 0, result


@click.group()
@click.version_option(__version__, prog_name="protocol2ecrf")
def cli() -> None:
    """Parse clinical trial protocols into draft eCRF templates.

    Exit codes:
      0 — success and round-trip validation passed
      1 — unexpected error
      2 — round-trip validation failed (see stderr for details)
    """


@cli.command("parse")
@click.argument("input_path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--out", "out_dir", type=click.Path(path_type=Path), required=True, help="Output directory"
)
@click.option(
    "--format",
    "formats",
    default="odm,redcap,json",
    help="Comma-separated list of output formats (odm, redcap, json)",
)
@click.option(
    "--use-llm/--no-llm",
    default=False,
    help="Enable optional LLM fallback (requires ANTHROPIC_API_KEY)",
)
@click.option("--quiet", is_flag=True, help="Suppress the safety banner on stderr")
def parse_cmd(input_path: Path, out_dir: Path, formats: str, use_llm: bool, quiet: bool) -> None:
    """Parse a protocol file and emit eCRF templates."""
    _print_banner(quiet)
    if use_llm:
        import os

        os.environ["PROTOCOL_TO_ECRF_USE_LLM"] = "true"
    format_list = [f.strip() for f in formats.split(",") if f.strip()]
    exit_code, _ = run_parse(input_path, out_dir, format_list)
    sys.exit(exit_code)


@cli.command("diff")
@click.argument("old", type=click.Path(exists=True, path_type=Path))
@click.argument("new", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--out", "out_dir", type=click.Path(path_type=Path), required=True, help="Output directory"
)
@click.option("--quiet", is_flag=True, help="Suppress the safety banner on stderr")
def diff_cmd(old: Path, new: Path, out_dir: Path, quiet: bool) -> None:
    """Diff two versions of the same protocol at the field level."""
    _print_banner(quiet)
    _, old_result = run_parse(old, out_dir / "_old", ["json"])
    _, new_result = run_parse(new, out_dir / "_new", ["json"])
    diff = diff_protocols(old_result, new_result)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "diff.json").write_text(diff.model_dump_json(indent=2), encoding="utf-8")
    (out_dir / "diff.md").write_text(render_diff_markdown(diff), encoding="utf-8")
    click.echo(
        f"Diff: +{len(diff.added)} added, -{len(diff.removed)} removed, ~{len(diff.changed)} changed"
    )


if __name__ == "__main__":
    cli()
