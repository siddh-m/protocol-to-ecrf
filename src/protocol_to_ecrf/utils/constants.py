"""Shared constants. Sentinel strings live here and are imported everywhere."""

NEEDS_REVIEW_SENTINEL = (
    "NEEDS_REVIEW: draft template, human review required before clinical use"
)

SAFETY_BANNER = (
    "WARNING: protocol-to-ecrf produces DRAFT CRF templates for human review. "
    "Outputs MUST be reviewed by a clinical data manager and validated against "
    "the source protocol before use in a live study. This tool is assistive, "
    "not autonomous."
)

CONFIDENCE_REVIEW_THRESHOLD = 0.8
"""Fields with confidence below this threshold are flagged needs_human_review."""

MIN_FIELDS_THRESHOLD = 5
"""LLM fallback triggers only when rule-based extraction yields fewer than this."""
