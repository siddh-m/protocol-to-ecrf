# protocol-to-ecrf — form preview

A zero-build-step HTML viewer for emitted ODM-XML CRF templates.

## Open

**Option 1 — local HTTP server (recommended).** Most modern browsers block
`fetch()` from `file://` URLs for security reasons. Start a static server
from the repo root and open the preview over HTTP:

```bash
python -m http.server 8000
```

Then open [http://localhost:8000/preview/](http://localhost:8000/preview/).

**Option 2 — double-click `index.html`.** Works in Firefox with local-file
fetch relaxed, but NOT in Chrome / Edge out of the box.

## What it shows

- Every `<FormDef>` as a native HTML form with the form name as the heading.
- The `<Annotation><Comment>` on each form (which carries the `NEEDS_REVIEW`
  sentinel) rendered as a prominent draft banner at the top of the card.
- Every `<ItemDef>` as an appropriate input: text for `text`, number for
  `integer` / `float`, date for `date`, radio group resolved through
  `<CodeListRef>` for codelist-bound fields.
- Fields carrying an `<Alias Context="internal" Name="needs_review"/>`
  child get a visible yellow "NEEDS HUMAN REVIEW" pill next to the label.

## Customising the input

Edit the path in the "ODM file" input at the top. The default points at
`../examples/synthetic-oncology-phase2/study.xml` which is populated
once US-018 runs.

## Files

- `index.html` — layout and script loader
- `preview.css` — styling (no framework)
- `preview.js` — ODM parser and renderer (vanilla JavaScript, no imports)
