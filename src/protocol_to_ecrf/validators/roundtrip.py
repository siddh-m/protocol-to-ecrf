"""Round-trip validators for emitted ODM XML and REDCap CSV artifacts."""

from __future__ import annotations

import csv
import io

from lxml import etree
from pydantic import BaseModel, ConfigDict, Field

from protocol_to_ecrf.emitters.odm import ODM_NS
from protocol_to_ecrf.emitters.redcap import REDCAP_COLUMNS
from protocol_to_ecrf.models.schemas import ProtocolField


class ValidationReport(BaseModel):
    """Outcome of a round-trip validation."""

    model_config = ConfigDict(extra="forbid")

    passed: bool
    field_count_expected: int
    field_count_actual: int
    type_mismatches: list[dict[str, str]] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    extra_fields: list[str] = Field(default_factory=list)
    low_confidence_flagged: list[str] = Field(default_factory=list)
    error_messages: list[str] = Field(default_factory=list)


_ODM_TYPE_TO_SOURCE = {
    "text": {"text", "radio", "date"},
    "integer": {"integer", "scale"},
    "float": {"float"},
    "date": {"date"},
    "boolean": {"checkbox"},
}


def validate_odm(xml: bytes, source_fields: list[ProtocolField]) -> ValidationReport:
    """Re-parse emitted ODM and assert parity with the source field list."""
    errors: list[str] = []
    try:
        root = etree.fromstring(xml)
    except etree.XMLSyntaxError as e:
        return ValidationReport(
            passed=False,
            field_count_expected=len(source_fields),
            field_count_actual=0,
            missing_fields=[f.oid for f in source_fields],
            error_messages=[f"XML parse error: {e}"],
        )

    item_defs = root.findall(f".//{{{ODM_NS}}}ItemDef")
    actual_oids = {el.attrib["OID"]: el for el in item_defs}
    source_oids = {f.oid: f for f in source_fields}

    missing = sorted(source_oids.keys() - actual_oids.keys())
    extra = sorted(actual_oids.keys() - source_oids.keys())
    type_mismatches: list[dict[str, str]] = []

    for oid, source_field in source_oids.items():
        if oid not in actual_oids:
            continue
        odm_type = actual_oids[oid].attrib.get("DataType", "text")
        allowed = _ODM_TYPE_TO_SOURCE.get(odm_type, set())
        if source_field.data_type not in allowed:
            type_mismatches.append(
                {"oid": oid, "source": source_field.data_type, "odm": odm_type}
            )

    low_confidence_flagged: list[str] = []
    for oid, source_field in source_oids.items():
        if not source_field.needs_human_review:
            continue
        if oid not in actual_oids:
            continue
        aliases = actual_oids[oid].findall(f"{{{ODM_NS}}}Alias")
        if not any(a.attrib.get("Name") == "needs_review" for a in aliases):
            errors.append(
                f"Field {oid} has confidence < 0.8 but no needs_review alias in ODM"
            )
        else:
            low_confidence_flagged.append(oid)

    passed = not missing and not extra and not type_mismatches and not errors
    return ValidationReport(
        passed=passed,
        field_count_expected=len(source_fields),
        field_count_actual=len(actual_oids),
        type_mismatches=type_mismatches,
        missing_fields=missing,
        extra_fields=extra,
        low_confidence_flagged=low_confidence_flagged,
        error_messages=errors,
    )


def validate_redcap(csv_bytes: bytes, source_fields: list[ProtocolField]) -> ValidationReport:
    """Re-parse emitted REDCap CSV and assert parity with the source field list."""
    errors: list[str] = []
    try:
        reader = csv.DictReader(io.StringIO(csv_bytes.decode("utf-8")))
    except UnicodeDecodeError as e:
        return ValidationReport(
            passed=False,
            field_count_expected=len(source_fields),
            field_count_actual=0,
            error_messages=[f"CSV decode error: {e}"],
        )

    if reader.fieldnames != REDCAP_COLUMNS:
        errors.append(
            f"CSV columns drifted from canonical: got {reader.fieldnames}"
        )

    # Skip the first sentinel form_notes row.
    rows = [r for r in reader if r.get("Field Type") != "notes"]

    if len(rows) != len(source_fields):
        errors.append(
            f"Expected {len(source_fields)} data rows but found {len(rows)}"
        )

    # Check low-confidence propagation. Use .get() throughout because the
    # column list may have drifted — that's a separate error we already flagged.
    low_conf_expected = {f.label for f in source_fields if f.needs_human_review}
    low_conf_flagged: list[str] = []
    for row in rows:
        if row.get("Field Annotation", "") == "@NEEDS_REVIEW" and row.get("Field Label", "") in low_conf_expected:
            low_conf_flagged.append(row["Field Label"])
    missing_flags = sorted(low_conf_expected - set(low_conf_flagged))
    if missing_flags:
        errors.append(
            f"Low-confidence fields missing @NEEDS_REVIEW in CSV: {missing_flags}"
        )

    # Codelist-bound fields must have a non-empty Choices column.
    for row in rows:
        if row.get("Field Type", "") == "radio" and not row.get("Choices, Calculations, OR Slider Labels", ""):
            errors.append(
                f"Radio field {row.get('Variable / Field Name', '?')} has empty choices"
            )

    passed = not errors
    return ValidationReport(
        passed=passed,
        field_count_expected=len(source_fields),
        field_count_actual=len(rows),
        low_confidence_flagged=low_conf_flagged,
        error_messages=errors,
    )
