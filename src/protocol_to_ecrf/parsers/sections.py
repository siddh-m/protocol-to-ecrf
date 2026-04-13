"""Protocol section detector — segments a list of Pages into named sections."""

from __future__ import annotations

import re
from typing import get_args

from pydantic import BaseModel, ConfigDict, Field

from protocol_to_ecrf.models.schemas import SectionName
from protocol_to_ecrf.parsers.text import Page

# Heading patterns. Each maps a regex to a target SectionName.
# Compiled once at import time with IGNORECASE + MULTILINE.
_HEADING_PATTERNS: dict[str, SectionName] = {
    r"schedule\s+of\s+(assessments|events|procedures|activities)": "visit_schedule",
    r"(eligibility|inclusion\s*/\s*exclusion|subject\s+selection|inclusion\s+criteria|exclusion\s+criteria)": "eligibility",
    r"(primary|secondary)\s+(outcome|endpoint)": "outcomes",
    r"(adverse\s+event|ae\s+reporting|safety\s+(monitoring|reporting|assessments?))": "ae_reporting",
}
_COMPILED: list[tuple[re.Pattern[str], SectionName]] = [
    (re.compile(pat, re.IGNORECASE | re.MULTILINE), name)
    for pat, name in _HEADING_PATTERNS.items()
]


class Section(BaseModel):
    """A contiguous named section of the protocol."""

    model_config = ConfigDict(extra="forbid")

    name: SectionName
    pages: list[int] = Field(default_factory=list)
    text: str


def detect_sections(pages: list[Page]) -> list[Section]:
    """Segment pages into Sections using heading-regex anchoring.

    A section runs from its heading match to the next heading. Pages that
    never land in a named section fall into a single trailing 'other' bucket.
    """
    if not pages:
        return []

    # Scan every page for heading matches, recording (page_index, section_name).
    anchors: list[tuple[int, SectionName]] = []
    for idx, page in enumerate(pages):
        for pattern, section in _COMPILED:
            if pattern.search(page.text):
                anchors.append((idx, section))
                break  # one heading per page — avoids double-assignment

    if not anchors:
        return [
            Section(
                name="other",
                pages=[p.number for p in pages],
                text="\n\n".join(p.text for p in pages),
            )
        ]

    # Walk anchors and build sections from anchor[i] to anchor[i+1] - 1.
    sections: list[Section] = []
    first_anchor_idx = anchors[0][0]
    if first_anchor_idx > 0:
        head_pages = pages[:first_anchor_idx]
        sections.append(
            Section(
                name="other",
                pages=[p.number for p in head_pages],
                text="\n\n".join(p.text for p in head_pages),
            )
        )

    for i, (page_idx, section_name) in enumerate(anchors):
        end_idx = anchors[i + 1][0] if i + 1 < len(anchors) else len(pages)
        sliced = pages[page_idx:end_idx]
        sections.append(
            Section(
                name=section_name,
                pages=[p.number for p in sliced],
                text="\n\n".join(p.text for p in sliced),
            )
        )

    return sections


def all_section_names() -> tuple[str, ...]:
    """Return every legal SectionName literal — handy for enumerating outputs."""
    return tuple(get_args(SectionName))
