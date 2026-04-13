"""US-004 — section detector tests."""

from protocol_to_ecrf.parsers.sections import Section, all_section_names, detect_sections
from protocol_to_ecrf.parsers.text import Page


def _page(n: int, text: str) -> Page:
    return Page(number=n, text=text)


def test_all_four_target_sections_detected() -> None:
    pages = [
        _page(1, "Title page — no headings"),
        _page(2, "Inclusion / Exclusion\nAged 18 to 75."),
        _page(3, "Primary Endpoint\nOverall survival at 12 months."),
        _page(4, "Schedule of Assessments\nVisit 1\tScreening"),
        _page(5, "Adverse Event reporting\nAll SAEs within 24h."),
    ]
    sections = detect_sections(pages)
    names = [s.name for s in sections]
    # Expect 'other' (title page) + eligibility + outcomes + visit_schedule + ae_reporting
    assert "other" in names
    assert "eligibility" in names
    assert "outcomes" in names
    assert "visit_schedule" in names
    assert "ae_reporting" in names


def test_missing_sections_returns_only_detected() -> None:
    pages = [
        _page(1, "Inclusion criteria\nAged 18+."),
        _page(2, "Primary endpoint\nMortality."),
    ]
    sections = detect_sections(pages)
    names = [s.name for s in sections]
    assert names == ["eligibility", "outcomes"]


def test_no_headings_falls_back_to_single_other_section() -> None:
    pages = [_page(1, "Just prose."), _page(2, "No headings here.")]
    sections = detect_sections(pages)
    assert len(sections) == 1
    assert sections[0].name == "other"
    assert sections[0].pages == [1, 2]


def test_case_insensitive_matching() -> None:
    pages = [_page(1, "ELIGIBILITY\nCriteria..."), _page(2, "adverse event reporting")]
    sections = detect_sections(pages)
    assert [s.name for s in sections] == ["eligibility", "ae_reporting"]


def test_section_text_accumulates_across_pages() -> None:
    pages = [_page(1, "Eligibility"), _page(2, "body line"), _page(3, "Primary Endpoint")]
    sections = detect_sections(pages)
    elig = next(s for s in sections if s.name == "eligibility")
    assert "Eligibility" in elig.text
    assert "body line" in elig.text
    # Section spans both pages.
    assert elig.pages == [1, 2]


def test_empty_pages_returns_empty_list() -> None:
    assert detect_sections([]) == []


def test_all_section_names_helper() -> None:
    names = set(all_section_names())
    assert {"visit_schedule", "eligibility", "outcomes", "ae_reporting", "other"} <= names


def test_section_pydantic_rejects_extra_fields() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Section(name="other", pages=[1], text="x", extra_field="nope")  # type: ignore[call-arg]
