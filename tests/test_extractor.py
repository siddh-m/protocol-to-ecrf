"""US-006 — rule-based extractor tests."""

from pathlib import Path

from protocol_to_ecrf.parsers.extractor import RuleBasedExtractor
from protocol_to_ecrf.parsers.sections import detect_sections
from protocol_to_ecrf.parsers.text import extract_text


def test_extractor_produces_fields_from_synthetic_fixture(protocol_fixture: Path) -> None:
    pages = extract_text(protocol_fixture)
    sections = detect_sections(pages)
    fields = RuleBasedExtractor().extract(sections)

    assert len(fields) >= 1, f"Expected >=1 field from {protocol_fixture.name}"
    for field in fields:
        assert field.source == "rule"
        assert field.provenance.page >= 1
        assert field.provenance.section in {"eligibility", "outcomes"}
        assert 0.0 <= field.confidence <= 1.0
        assert field.oid.startswith("IT.")


def test_range_constraint_is_detected() -> None:
    from protocol_to_ecrf.parsers.sections import Section

    sec = Section(
        name="eligibility",
        pages=[1],
        text="Inclusion Criteria\nAged 18 to 75 years at consent.",
    )
    fields = RuleBasedExtractor().extract([sec])
    # Find the age field by label substring.
    age = next(f for f in fields if "18" in f.label or "ged" in f.label.lower())
    assert age.data_type == "integer"
    assert age.constraints.get("min") == 18.0
    assert age.constraints.get("max") == 75.0
    assert age.units in {"years", "year"}


def test_date_pattern_produces_date_type() -> None:
    from protocol_to_ecrf.parsers.sections import Section

    sec = Section(
        name="outcomes",
        pages=[1],
        text="Primary Endpoint\nDate of progression recorded at every visit.",
    )
    fields = RuleBasedExtractor().extract([sec])
    assert any(f.data_type == "date" for f in fields)


def test_oid_is_stable_across_runs() -> None:
    from protocol_to_ecrf.parsers.sections import Section

    sec = Section(name="eligibility", pages=[2], text="Aged 18 to 75.")
    a = RuleBasedExtractor().extract([sec])
    b = RuleBasedExtractor().extract([sec])
    assert [f.oid for f in a] == [f.oid for f in b]
