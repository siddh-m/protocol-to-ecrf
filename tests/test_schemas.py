"""US-002 — schema round-trip and confidence-threshold tests."""

from protocol_to_ecrf.models.schemas import (
    ExtractionResult,
    FormDefinition,
    ProtocolField,
    SourceRef,
    StudyMetadata,
)


def _make_field(confidence: float) -> ProtocolField:
    return ProtocolField(
        oid="IT.DEMO.AGE",
        label="Age at screening",
        data_type="integer",
        units="years",
        required=True,
        constraints={"min": 18, "max": 99},
        codelist_oid=None,
        confidence=confidence,
        provenance=SourceRef(page=3, section="eligibility", excerpt="aged 18 to 99"),
        source="rule",
    )


def test_needs_human_review_flips_below_threshold() -> None:
    assert _make_field(0.95).needs_human_review is False
    assert _make_field(0.80).needs_human_review is False
    assert _make_field(0.79).needs_human_review is True
    assert _make_field(0.60).needs_human_review is True


def test_extraction_result_round_trips_json() -> None:
    result = ExtractionResult(
        study=StudyMetadata(
            study_oid="S.DEMO",
            short_title="Demo study",
            protocol_id="DEMO-001",
            version="1.0",
        ),
        forms=[FormDefinition(oid="F.DEMO", name="Demographics", fields=[_make_field(0.9)])],
    )
    payload = result.model_dump_json()
    parsed = ExtractionResult.model_validate_json(payload)
    assert parsed.study.protocol_id == "DEMO-001"
    assert parsed.forms[0].fields[0].label == "Age at screening"
    assert parsed.status == "draft-needs-review"
