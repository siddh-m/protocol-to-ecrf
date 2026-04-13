"""Rule-based ProtocolField extractor.

Walks eligibility and outcomes sections, infers a data type, captures units
and constraints, populates provenance back to the source page/section, and
assigns confidence scores. Does NOT handle visit-schedule tables — US-007
owns that path.
"""

from __future__ import annotations

from hashlib import blake2b

from protocol_to_ecrf.models.schemas import DataType, ProtocolField, SourceRef
from protocol_to_ecrf.parsers.patterns import (
    DATE_PATTERN,
    FLOAT_HINT,
    RANGE_PATTERN,
    SCALE_PATTERN,
    UNIT_PATTERN,
    YES_NO_PATTERN,
)
from protocol_to_ecrf.parsers.sections import Section


def _stable_oid(label: str, data_type: str) -> str:
    digest = blake2b(f"{label}|{data_type}".encode("utf-8"), digest_size=8).hexdigest()
    return f"IT.{digest.upper()}"


def _detect_type(line: str) -> tuple[DataType, float]:
    """Return the most specific matching data type and a confidence score."""
    if SCALE_PATTERN.search(line):
        return "scale", 0.9
    if YES_NO_PATTERN.search(line):
        return "radio", 0.9
    if DATE_PATTERN.search(line):
        return "date", 0.9
    if FLOAT_HINT.search(line):
        return "float", 0.85
    if RANGE_PATTERN.search(line):
        return "integer", 0.85
    # Fallback — text field with lower confidence because we guessed.
    return "text", 0.7


def _detect_units(line: str) -> str | None:
    match = UNIT_PATTERN.search(line)
    return match.group(1) if match else None


def _detect_range(line: str) -> dict[str, float] | None:
    match = RANGE_PATTERN.search(line)
    if not match:
        return None
    lo = float(match.group(1))
    hi = float(match.group(2))
    return {"min": lo, "max": hi}


def _label_from_line(line: str) -> str:
    cleaned = line.strip()
    # Trim trailing prose after the first sentence separator.
    for sep in [" — ", ". ", "; "]:
        idx = cleaned.find(sep)
        if 0 < idx < 80:
            cleaned = cleaned[:idx]
            break
    return cleaned[:120]


def _extract_from_section(section: Section) -> list[ProtocolField]:
    fields: list[ProtocolField] = []
    seen_oids: set[str] = set()
    # Only eligibility and outcomes sections produce fields at this stage.
    if section.name not in {"eligibility", "outcomes"}:
        return fields

    for raw_line in section.text.splitlines():
        line = raw_line.strip()
        if len(line) < 6 or line.endswith(":"):
            continue
        data_type, confidence = _detect_type(line)
        units = _detect_units(line)
        constraints = _detect_range(line) or {}
        # Inclusion criteria are required; outcomes are required too.
        required = section.name == "eligibility" or section.name == "outcomes"
        label = _label_from_line(line)
        oid = _stable_oid(label, data_type)
        if oid in seen_oids:
            continue
        seen_oids.add(oid)
        # Source page: first page in the section's page list.
        page = section.pages[0] if section.pages else 1
        excerpt = line[:400]
        fields.append(
            ProtocolField(
                oid=oid,
                label=label,
                data_type=data_type,
                units=units,
                required=required,
                constraints=constraints,
                codelist_oid=None,
                confidence=confidence,
                provenance=SourceRef(page=page, section=section.name, excerpt=excerpt),
                source="rule",
            )
        )
    return fields


class RuleBasedExtractor:
    """Stateless extractor — exposed as a class to match the LLM extractor shape."""

    def extract(self, sections: list[Section]) -> list[ProtocolField]:
        fields: list[ProtocolField] = []
        for section in sections:
            fields.extend(_extract_from_section(section))
        return fields
