"""US-019 — end-to-end smoke test.

Runs the full CLI pipeline against a synthetic fixture (default) or a cached
real protocol PDF if the @pytest.mark.smoke filter is passed AND the file
is present under tests/fixtures/protocols/real/.

This double duty lets the smoke test live in the default CI run (against
the synthetic fixture, fast and deterministic) while still offering a
real-world pass via `uv run pytest -m smoke` when a reviewer wants it.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest
from click.testing import CliRunner

from protocol_to_ecrf.cli.main import cli

SYNTHETIC_DOCX = (
    Path(__file__).resolve().parent
    / "fixtures"
    / "protocols"
    / "synthetic"
    / "minimal_oncology.docx"
)
REAL_PDF_DIR = Path(__file__).resolve().parent / "fixtures" / "protocols" / "real"


def _find_real_pdf() -> Path | None:
    if not REAL_PDF_DIR.exists():
        return None
    pdfs = sorted(REAL_PDF_DIR.glob("*.pdf"))
    return pdfs[0] if pdfs else None


def _assert_end_to_end_outputs(out_dir: Path) -> None:
    assert (out_dir / "study.xml").exists(), "missing study.xml"
    assert (out_dir / "redcap_dict.csv").exists(), "missing redcap_dict.csv"
    assert (out_dir / "extracted.json").exists(), "missing extracted.json"
    xml = (out_dir / "study.xml").read_bytes()
    assert b"NEEDS_REVIEW" in xml, "ODM missing NEEDS_REVIEW sentinel"
    assert b"ODM" in xml
    csv_text = (out_dir / "redcap_dict.csv").read_text(encoding="utf-8")
    assert "Variable / Field Name" in csv_text
    assert "form_notes" in csv_text
    assert "NEEDS_REVIEW" in csv_text


def test_end_to_end_against_synthetic_fixture(tmp_path: Path) -> None:
    """Synthetic smoke — runs in the default CI suite."""
    runner = CliRunner()
    out = tmp_path / "smoke-synthetic"
    result = runner.invoke(cli, ["parse", str(SYNTHETIC_DOCX), "--out", str(out), "--quiet"])
    assert result.exit_code == 0, result.output
    _assert_end_to_end_outputs(out)

    # Confidence histogram — exact values are implementation detail, but
    # we assert that the rule-based extractor surfaces at least one
    # needs_human_review field (the conservative default).
    import json as _json

    extracted = _json.loads((out / "extracted.json").read_text(encoding="utf-8"))
    confs = Counter()
    for form in extracted["forms"]:
        for field in form["fields"]:
            bucket = "low" if field["confidence"] < 0.8 else "high"
            confs[bucket] += 1
    assert confs["low"] >= 1, "expected at least one low-confidence field"


@pytest.mark.smoke
@pytest.mark.network
def test_end_to_end_against_cached_real_protocol(tmp_path: Path) -> None:
    """Real-protocol smoke — skipped unless `-m smoke` is passed AND the
    cached PDF is present under tests/fixtures/protocols/real/."""
    real_pdf = _find_real_pdf()
    if real_pdf is None:
        pytest.skip(
            "no cached real protocol PDF found; see tests/fixtures/protocols/real/README.md"
        )
    runner = CliRunner()
    out = tmp_path / "smoke-real"
    result = runner.invoke(cli, ["parse", str(real_pdf), "--out", str(out), "--quiet"])
    # Real-world PDFs are messy — accept exit 0 OR exit 2 (validation failure)
    # as "the pipeline ran". A crash (exit 1) is a real failure.
    assert result.exit_code in {0, 2}, result.output
    # Even when validation fails, the files should exist.
    assert (out / "extracted.json").exists() or result.exit_code == 1
