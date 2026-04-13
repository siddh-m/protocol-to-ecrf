"""Visit Schedule table parser.

Extracts the Schedule of Assessments table from a protocol and maps columns
to visits and rows to assessments. Tolerant of missing headers and returns
None when no table is detected so callers can treat it as "no schedule".
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from protocol_to_ecrf.models.schemas import VisitSchedule
from protocol_to_ecrf.parsers.sections import Section
from protocol_to_ecrf.parsers.text import Page

logger = logging.getLogger(__name__)

_VISIT_LINE_PATTERN = re.compile(
    r"visit\s+(\d+)\s*(?:[—–\-]\s*)?(.*)",
    re.IGNORECASE,
)


def parse_visit_schedule(
    section: Section | None,
    pages: list[Page],
    source_path: Path | None = None,
) -> VisitSchedule | None:
    """Parse a Schedule-of-Assessments section into a VisitSchedule.

    Current implementation is deliberately conservative: it walks the
    section text for `Visit N — ...` prose lines and treats each match as a
    visit column. A richer grid-style parser lands when we have a real
    PDF fixture with a genuine table — synthetic DOCX fixtures use prose
    by design.

    Returns None when no visits can be recovered so the caller can skip the
    VisitSchedule entry in the ExtractionResult.
    """
    if section is None or section.name != "visit_schedule":
        return None

    visits: list[str] = []
    for raw in section.text.splitlines():
        match = _VISIT_LINE_PATTERN.search(raw.strip())
        if match:
            num, rest = match.group(1), match.group(2).strip()
            label = f"Visit {num}" + (f" — {rest[:60]}" if rest else "")
            visits.append(label)

    if not visits:
        logger.info("visit_schedule section found but no Visit N lines recognised")
        return None

    # For the synthetic prose format we don't have per-visit assessment rows,
    # so leave assessments/cells empty. The VisitSchedule still carries visits
    # + source pages which is enough for downstream emission to signal "there
    # is a schedule" without fabricating cells.
    return VisitSchedule(
        visits=visits,
        assessments=[],
        cells=[],
        source_pages=sorted(set(section.pages)),
    )
