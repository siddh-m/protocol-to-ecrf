# protocol-to-ecrf

> **Draft — placeholder README. US-016 will rewrite this with full motivation, architecture diagram, usage examples, safety posture, and limitations.**

A Python pipeline that parses clinical trial protocol documents (PDF and DOCX) and automatically generates **draft** electronic Case Report Form (eCRF) templates for **OpenClinica** (CDISC ODM-XML 1.3.2) and **REDCap** (data dictionary CSV).

**This tool is assistive, not autonomous.** Every output is marked draft and must be reviewed by a clinical data manager before use in a live study.

## Status

Under construction via the Ralph autonomous agent loop. See `prd.json` for the 19-story implementation plan and `progress.txt` for the current iteration log.

## Safety Posture (non-negotiable)

1. Outputs are always draft and carry a `NEEDS_REVIEW` sentinel.
2. Any extracted field with confidence < 0.8 is flagged `needs_human_review`.
3. The optional LLM fallback may never fabricate fields not present in the source protocol.
4. Round-trip validation must pass or the CLI exits non-zero.

Full details are in `AGENTS.md` and will be expanded in this README by US-016.

## License

MIT
