# examples/

Committed sample outputs so a repo visitor can inspect the tool's results
without installing anything.

## `synthetic-oncology-phase2/`

Full output of running the CLI against `tests/fixtures/protocols/synthetic/minimal_oncology.docx`:

| File | What it is |
|---|---|
| `input.docx` | The synthetic protocol used as input (copy of the test fixture) |
| `extracted.json` | Structured intermediate representation (`ExtractionResult`) |
| `study.xml` | CDISC ODM-XML 1.3.2 CRF template (OpenClinica-compatible) |
| `redcap_dict.csv` | REDCap data-dictionary CSV (18 canonical columns) |
| `run.log` | Full CLI transcript including the safety banner |

### Reproduce

```bash
./scripts/regenerate_examples.sh
```

or manually:

```bash
uv run protocol2ecrf parse \
    tests/fixtures/protocols/synthetic/minimal_oncology.docx \
    --out examples/synthetic-oncology-phase2
```

### Interpreting the output

- **13 of 14 fields** carry `needs_human_review=True` — this is expected.
  The rule-based extractor deliberately assigns lower confidence (0.7) to
  any eligibility line whose type cannot be inferred unambiguously, so the
  reviewer sees the safety prompt on most fields. This is not a bug.
- Every output file carries the `NEEDS_REVIEW` sentinel — look for it in
  the `<Annotation><Comment>` of the ODM form, the `form_notes` row of
  the CSV, and the `"status": "draft-needs-review"` key in the JSON.
- The `study.xml` is designed to be opened in `preview/index.html` (see
  the preview README for how to launch the form viewer).
