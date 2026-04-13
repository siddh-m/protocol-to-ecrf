"""US-007 — visit schedule parser tests."""

from protocol_to_ecrf.parsers.sections import Section
from protocol_to_ecrf.parsers.visit_schedule import parse_visit_schedule


def test_parses_prose_visits() -> None:
    section = Section(
        name="visit_schedule",
        pages=[4, 5],
        text=(
            "Schedule of Assessments\n"
            "Visit 1 — Screening, Day -14 to Day 0.\n"
            "Visit 2 — Baseline, Day 1.\n"
            "Visit 3 — Week 4.\n"
            "Visit 4 — Week 12 (primary endpoint)."
        ),
    )
    schedule = parse_visit_schedule(section, pages=[])
    assert schedule is not None
    assert len(schedule.visits) == 4
    assert schedule.visits[0].startswith("Visit 1")
    assert schedule.source_pages == [4, 5]


def test_returns_none_when_no_visit_lines() -> None:
    section = Section(
        name="visit_schedule",
        pages=[4],
        text="Schedule of Assessments\nTable not recognisable as visits.",
    )
    assert parse_visit_schedule(section, pages=[]) is None


def test_returns_none_when_wrong_section() -> None:
    section = Section(name="eligibility", pages=[1], text="Aged 18+.")
    assert parse_visit_schedule(section, pages=[]) is None


def test_returns_none_when_section_missing() -> None:
    assert parse_visit_schedule(None, pages=[]) is None
