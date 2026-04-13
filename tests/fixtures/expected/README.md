# Golden-file fixtures

This directory holds hand-written reference outputs used by the emitter
and validator tests. Each fixture is the expected output for one synthetic
protocol and is compared against the emitter's actual output after
normalisation via `tests.test_utils.normalize_odm`.

## Fixtures

- `minimal.xml` — the minimum-valid ODM document: one study, one form,
  one item group, two items, one codelist. This is the anchor US-009 builds
  its emitter toward — if the emitter's output disagrees with this file, the
  emitter is wrong, not the fixture.

## Updating

If you deliberately change an emitter and need to refresh the goldens,
regenerate them by running `uv run pytest tests/ --update-goldens` (if
implemented) or by copying the emitter's actual output into this directory
and diffing carefully against the previous version.
