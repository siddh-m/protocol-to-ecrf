"""US-010 — REDCap data dictionary CSV emitter tests."""

import csv
import io

from protocol_to_ecrf.emitters.redcap import REDCAP_COLUMNS, emit_redcap
from protocol_to_ecrf.models.schemas import (
    FormDefinition,
    ProtocolField,
    SourceRef,
)
from protocol_to_ecrf.terminology.matcher import CodeItem, Codelist


def _field(
    label: str, confidence: float = 0.9, codelist_oid: str | None = None, data_type="integer"
) -> ProtocolField:
    return ProtocolField(
        oid=f"IT.{label.replace(' ', '_').upper()}",
        label=label,
        data_type=data_type,
        units="years" if data_type == "integer" else None,
        required=True,
        constraints={"min": 18, "max": 99} if data_type == "integer" else {},
        codelist_oid=codelist_oid,
        confidence=confidence,
        provenance=SourceRef(page=1, section="eligibility", excerpt=label),
        source="rule",
    )


def _form() -> FormDefinition:
    return FormDefinition(oid="F.DEMO", name="Demographics", fields=[])


def _yes_no_codelist() -> Codelist:
    return Codelist(
        oid="CL.YES_NO",
        name="Yes/No Response",
        source="internal",
        version="1.0",
        label_hints=[],
        codes=[CodeItem(code="Y", decode="Yes"), CodeItem(code="N", decode="No")],
    )


def _parse(csv_bytes: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8"))))


def test_columns_are_exactly_the_18_canonical_redcap_columns() -> None:
    csv_bytes = emit_redcap(_form(), [_field("Age")], [])
    reader = csv.DictReader(io.StringIO(csv_bytes.decode("utf-8")))
    assert reader.fieldnames == REDCAP_COLUMNS
    assert len(REDCAP_COLUMNS) == 18


def test_first_row_carries_needs_review_sentinel() -> None:
    csv_bytes = emit_redcap(_form(), [_field("Age")], [])
    rows = _parse(csv_bytes)
    assert rows[0]["Variable / Field Name"] == "form_notes"
    assert "NEEDS_REVIEW" in rows[0]["Field Annotation"]


def test_codelist_bound_field_emits_radio_with_choices() -> None:
    field = _field("History of smoking", codelist_oid="CL.YES_NO", data_type="radio")
    csv_bytes = emit_redcap(_form(), [field], [_yes_no_codelist()])
    rows = _parse(csv_bytes)
    smoking_row = next(r for r in rows if r["Variable / Field Name"] == "history_of_smoking")
    assert smoking_row["Field Type"] == "radio"
    assert smoking_row["Choices, Calculations, OR Slider Labels"] == "1, Yes | 2, No"


def test_low_confidence_field_gets_needs_review_annotation() -> None:
    csv_bytes = emit_redcap(_form(), [_field("Prior treatment", confidence=0.6)], [])
    rows = _parse(csv_bytes)
    low_row = next(r for r in rows if r["Variable / Field Name"] == "prior_treatment")
    assert low_row["Field Annotation"] == "@NEEDS_REVIEW"


def test_integer_field_gets_validation_type_and_min_max() -> None:
    csv_bytes = emit_redcap(_form(), [_field("Age")], [])
    rows = _parse(csv_bytes)
    age_row = next(r for r in rows if r["Variable / Field Name"] == "age")
    assert age_row["Text Validation Type OR Show Slider Number"] == "integer"
    assert age_row["Text Validation Min"] == "18"
    assert age_row["Text Validation Max"] == "99"
    assert age_row["Required Field?"] == "y"


def test_variable_names_are_snake_case_and_bounded() -> None:
    f = _field("A very long field label with many words that should be truncated")
    csv_bytes = emit_redcap(_form(), [f], [])
    rows = _parse(csv_bytes)
    name = next(r["Variable / Field Name"] for r in rows if "very" in r["Variable / Field Name"])
    assert len(name) <= 26
    assert name == name.lower()
    assert "," not in name
