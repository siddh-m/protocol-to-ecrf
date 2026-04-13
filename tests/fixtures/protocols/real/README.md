# Real protocol cache

This directory holds one cached public protocol PDF from ClinicalTrials.gov,
used exclusively by the end-to-end smoke test in `tests/test_smoke.py`.

**The PDF itself is gitignored** — only this README is tracked. The smoke
test fetches or copies the PDF on demand (see US-019).

## Why not commit the PDF?

1. Keeps the repo small.
2. Avoids any ambiguity about redistributing content that belongs to the
   original sponsor.
3. Forces the smoke test to acquire a fresh copy so reviewers can see where
   the data originated.
