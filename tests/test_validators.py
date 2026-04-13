"""US-011 — round-trip validator tests (including mutation tests)."""

from protocol_to_ecrf.emitters.odm import emit_odm
from protocol_to_ecrf.emitters.redcap import emit_redcap
from protocol_to_ecrf.models.schemas import (
    FormDefinition,
    ProtocolField,
    SourceRef,
    StudyMetadata,
)
from protocol_to_ecrf.terminology.matcher import CodeItem, Codelist
from protocol_to_ecrf.validators.roundtrip import validate_odm, validate_redcap


def _study() -> StudyMetadata:
    return StudyMetadata(
        study_oid="S.DEMO",
        short_title="Demo Study",
        protocol_id="DEMO-001",
        version="1.0",
    )


def _form() -> FormDefinition:
    return FormDefinition(oid="F.DEMO", name="Demographics", fields=[])


def _field(label: str, confidence: float = 0.9) -> ProtocolField:
    return ProtocolField(
        oid=f"IT.{label.replace(' ', '_').upper()}",
        label=label,
        data_type="integer",
        units="years",
        required=True,
        constraints={"min": 18, "max": 99},
        codelist_oid=None,
        confidence=confidence,
        provenance=SourceRef(page=1, section="eligibility", excerpt=label),
        source="rule",
    )


def test_odm_round_trip_passes_for_valid_output() -> None:
    fields = [_field("Age"), _field("Height")]
    xml = emit_odm(form=_form(), fields=fields, codelists=[], study=_study())
    report = validate_odm(xml, source_fields=fields)
    assert report.passed
    assert report.field_count_expected == 2
    assert report.field_count_actual == 2


def test_odm_round_trip_flags_low_confidence_fields() -> None:
    fields = [_field("Age"), _field("Prior treatment", confidence=0.5)]
    xml = emit_odm(form=_form(), fields=fields, codelists=[], study=_study())
    report = validate_odm(xml, source_fields=fields)
    assert report.passed
    # The low-confidence field should appear in the flagged list.
    assert any("PRIOR" in oid for oid in report.low_confidence_flagged)


def test_odm_round_trip_fails_when_xml_is_corrupted() -> None:
    fields = [_field("Age")]
    xml = emit_odm(form=_form(), fields=fields, codelists=[], study=_study())
    # Mutation: rip out the ItemDef element entirely.
    corrupted = xml.replace(b"<ItemDef", b"<DeletedItemDef")
    report = validate_odm(corrupted, source_fields=fields)
    assert not report.passed
    assert len(report.missing_fields) >= 1


def test_redcap_round_trip_passes_for_valid_output() -> None:
    fields = [_field("Age"), _field("Height")]
    csv_bytes = emit_redcap(_form(), fields, [])
    report = validate_redcap(csv_bytes, source_fields=fields)
    assert report.passed, f"errors: {report.error_messages}"
    assert report.field_count_actual == 2


def test_redcap_round_trip_flags_low_confidence() -> None:
    fields = [_field("Age"), _field("Prior treatment", confidence=0.5)]
    csv_bytes = emit_redcap(_form(), fields, [])
    report = validate_redcap(csv_bytes, source_fields=fields)
    assert report.passed, f"errors: {report.error_messages}"
    assert "Prior treatment" in report.low_confidence_flagged


def test_redcap_round_trip_fails_when_column_dropped() -> None:
    fields = [_field("Age")]
    csv_bytes = emit_redcap(_form(), fields, [])
    # Mutation: drop the Field Annotation column from the header.
    corrupted = csv_bytes.replace(b"Field Annotation", b"Dropped Column")
    report = validate_redcap(corrupted, source_fields=fields)
    assert not report.passed


def test_redcap_round_trip_catches_radio_with_empty_choices() -> None:
    # Codelist-bound field but NO codelist supplied → emitter emits empty choices.
    bad = ProtocolField(
        oid="IT.X",
        label="X",
        data_type="radio",
        units=None,
        required=True,
        constraints={},
        codelist_oid="CL.MISSING",
        confidence=0.9,
        provenance=SourceRef(page=1, section="eligibility", excerpt="x"),
        source="rule",
    )
    csv_bytes = emit_redcap(_form(), [bad], [])
    report = validate_redcap(csv_bytes, source_fields=[bad])
    assert not report.passed
    assert any("empty choices" in msg for msg in report.error_messages)
