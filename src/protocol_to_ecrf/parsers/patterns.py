"""Compiled regex patterns shared across rule-based extractors."""

from __future__ import annotations

import re

# Unit detection — common clinical units.
UNIT_PATTERN = re.compile(
    r"\b(mg|ml|mL|kg|g|cm|mm|mmHg|bpm|IU|ng|pg|µg|mcg|percent|%|°C|celsius|years?|months?|weeks?|days?)\b",
    re.IGNORECASE,
)

# Numeric range like "aged 18 to 75" or "18-75 years".
RANGE_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:to|-|–)\s*(\d+(?:\.\d+)?)",
)

# Yes/no question — strong radio signal.
YES_NO_PATTERN = re.compile(
    r"\b(yes\s*/\s*no|yes\s+or\s+no|presence\s+or\s+absence)\b",
    re.IGNORECASE,
)

# Date indicator.
DATE_PATTERN = re.compile(
    r"\b(date\s+of|dob|birth\s*date|assessment\s+date|visit\s+date)\b",
    re.IGNORECASE,
)

# Integer vs float hint.
FLOAT_HINT = re.compile(r"\b(\d+\.\d+)\b")
INTEGER_HINT = re.compile(r"\b(\d+)\b")

# Scale pattern like "graded 1 to 5" or "scale 0-10".
SCALE_PATTERN = re.compile(
    r"\b(scale|graded?|score)\s+(?:of\s+)?(\d+)\s*(?:to|-|–)\s*(\d+)\b",
    re.IGNORECASE,
)
