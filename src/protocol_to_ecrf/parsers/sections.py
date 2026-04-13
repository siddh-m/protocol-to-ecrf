"""Protocol section detector — segments a flattened protocol into named sections.

Works at LINE level (not page level) so a single synthesised DOCX page can
still contain multiple heading anchors. Each emitted Section carries the set
of source page numbers it touched so downstream provenance stays correct.
"""

from __future__ import annotations

import re
from typing import get_args

from pydantic import BaseModel, ConfigDict, Field

from protocol_to_ecrf.models.schemas import SectionName
from protocol_to_ecrf.parsers.text import Page

# Heading patterns — each maps a regex to a target SectionName.
_HEADING_PATTERNS: dict[str, SectionName] = {
    r"schedule\s+of\s+(assessments|events|procedures|activities)": "visit_schedule",
    r"(eligibility|inclusion\s*/\s*exclusion|subject\s+selection|inclusion\s+criteria|exclusion\s+criteria)": "eligibility",
    r"(primary|secondary)\s+(outcome|endpoint)": "outcomes",
    r"(adverse\s+event|ae\s+reporting|safety\s+(monitoring|reporting|assessments?))": "ae_reporting",
}
_COMPILED: list[tuple[re.Pattern[str], SectionName]] = [
    (re.compile(pat, re.IGNORECASE), name) for pat, name in _HEADING_PATTERNS.items()
]


class Section(BaseModel):
    """A contiguous named section of the protocol."""

    model_config = ConfigDict(extra="forbid")

    name: SectionName
    pages: list[int] = Field(default_factory=list)
    text: str


def _match_heading(line: str) -> SectionName | None:
    """Return the SectionName this line headings into, or None if it's body text."""
    stripped = line.strip()
    if not stripped:
        return None
    # Heading lines are typically short; skip anything obviously prose (too long).
    if len(stripped) > 80:
        return None
    for pattern, name in _COMPILED:
        if pattern.search(stripped):
            return name
    return None


def detect_sections(pages: list[Page]) -> list[Section]:
    """Segment pages into Sections via line-level heading anchoring."""
    if not pages:
        return []

    # Flatten to (page_number, line) tuples preserving order.
    flat: list[tuple[int, str]] = []
    for page in pages:
        for line in page.text.splitlines():
            flat.append((page.number, line))

    if not flat:
        return []

    sections: list[Section] = []
    current_name: SectionName | None = None
    current_lines: list[str] = []
    current_pages: set[int] = set()

    def _flush(name: SectionName | None) -> None:
        if name is None:
            if not current_lines:
                return
            sections.append(
                Section(
                    name="other",
                    pages=sorted(current_pages),
                    text="\n".join(current_lines).strip(),
                )
            )
        else:
            sections.append(
                Section(
                    name=name,
                    pages=sorted(current_pages),
                    text="\n".join(current_lines).strip(),
                )
            )

    for page_no, line in flat:
        matched = _match_heading(line)
        if matched is not None:
            # Flush the accumulated buffer into the previous section.
            if current_lines:
                _flush(current_name)
            current_name = matched
            current_lines = [line]
            current_pages = {page_no}
        else:
            current_lines.append(line)
            current_pages.add(page_no)

    # Final flush.
    if current_lines:
        _flush(current_name)

    return sections


def all_section_names() -> tuple[str, ...]:
    """Return every legal SectionName literal."""
    return tuple(get_args(SectionName))
