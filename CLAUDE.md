@AGENTS.md

# Ralph Agent Instructions

This is a Python project using `uv` for package management. Use `uv run` to execute all Python commands.

## Key Commands

- `uv run protocol2ecrf parse INPUT --out DIR` — run the CLI on a protocol file (once US-014 lands)
- `uv run ruff check src/` — lint
- `uv run ruff format src/` — format
- `uv run pytest -m "not network and not llm and not smoke"` — run the default (offline) test suite
- `uv run pytest -m smoke` — run the end-to-end smoke test against the cached real protocol
- `uv run pytest -m llm` — run LLM fallback tests (requires `ANTHROPIC_API_KEY`)

## Project Structure (target shape after US-001 lands)

- `src/protocol_to_ecrf/models/` — Pydantic v2 schemas (`ProtocolField`, `FormDefinition`, `VisitSchedule`, `SourceRef`, etc.)
- `src/protocol_to_ecrf/parsers/` — document text extractor, section detector, rule-based extractor, visit-schedule table parser, LLM fallback
- `src/protocol_to_ecrf/terminology/` — controlled terminology catalogue and codelist matcher
- `src/protocol_to_ecrf/emitters/` — ODM-XML emitter, REDCap CSV emitter, JSON intermediate writer
- `src/protocol_to_ecrf/validators/` — round-trip validators, optional ODM XSD check, protocol diff
- `src/protocol_to_ecrf/cli/` — click CLI entry point
- `src/protocol_to_ecrf/utils/` — shared helpers (logging, LLM retry envelope)
- `tests/fixtures/protocols/synthetic/` — hand-crafted synthetic DOCX protocols (committed)
- `tests/fixtures/protocols/real/` — cached real protocol PDF (gitignored)
- `tests/fixtures/expected/` — golden-file reference outputs
- `preview/` — static HTML + vanilla JS form preview (no build step)
- `examples/` — committed sample outputs for repo visitors

## Codebase Patterns (pre-seeded — extend as Ralph discovers more)

The following patterns are pre-seeded from the reference project `auto-apply-job-engine`. They are the contract Ralph should follow from the first iteration — do not re-invent them.

- **`uv run` for all Python commands.** On Windows bash you may need `export PATH="$HOME/.local/bin:$PATH"` before `uv`.
- **LLM services take `llm: Any | None = None` in the constructor.** When omitted, the service lazily builds a default `ChatAnthropic` inside a `_build_default_llm()` helper. `langchain_anthropic` / `anthropic` imports live INSIDE the helper so offline tests never pay the import cost or need an API key.
- **LLM retry envelope is centralised in `src/protocol_to_ecrf/utils/llm.py::llm_ainvoke(llm, messages)`.** Every service that calls an LLM is a one-liner: `return await llm_ainvoke(self._get_llm(), messages)`. The helper wraps `tenacity.AsyncRetrying(stop_after_attempt(3), wait_exponential(min=1, max=10), reraise=True)` so the project-wide retry policy lives in one file.
- **LLM tests use a `_StubLLM` class** with `async def ainvoke(messages) -> _StubMessage(content)` that records calls in `self.calls` for prompt assertions. Mirror the pattern from `auto-apply-job-engine/tests/test_extractor.py::_StubLLM`.
- **JSON output from the LLM is parsed through `_parse_json_dict`** which tolerates plain strings, Anthropic's list-of-content-blocks shape, and triple-backtick fences. When LLM extraction lands, add this helper to `src/protocol_to_ecrf/parsers/llm_extractor.py` rather than inlining the parsing logic.
- **Golden-file tests for emitters.** For every synthetic fixture, commit an expected `study.xml` / `dict.csv` under `tests/fixtures/expected/` and diff the generated output against the expected file. A `normalize_odm(xml)` helper strips timestamps and stable-sorts attributes before comparison — keep it in `tests/test_utils.py`, NOT in `src/`.
- **`tests/conftest.py::pytest_collection_modifyitems` auto-skips `@pytest.mark.network` and `@pytest.mark.llm` unless those markers are passed on the CLI**, so `uv run pytest` stays offline-safe by default. Extend the same pattern for `@pytest.mark.smoke`.
- **Pydantic v2, not v1.** Use `BaseModel`, `model_config = ConfigDict(...)`, `@computed_field`, `model_validate_json`, `model_dump_json`. No `.dict()`, no `.json()`, no `@validator`.
- **Deterministic OIDs via content hash.** Use `blake2b(content, digest_size=8).hexdigest()` over a normalised `(name, type, label)` tuple. Running the emitter twice on the same input must yield byte-identical output. Tests assert this.
- **Safety posture is enforced in code, not comments.** The CLI banner (US-014), the `NEEDS_REVIEW` sentinel in every artifact (US-009, US-010), the `confidence < 0.8` review flag (US-002, US-011), and the exit-code-2-on-validation-failure rule (US-014) are the four safety layers. Never remove any of them. Never add a flag that suppresses any of them in CI.
- **`pdfplumber` is lazy.** `pdfplumber.open(path).pages` is an iterator; materialise into a list if you need to iterate twice. Close the PDF with a context manager.
- **`lxml.etree.Element` with explicit `nsmap={None: 'http://www.cdisc.org/ns/odm/v1.3'}`** for ODM emission. Do NOT use `ElementTree` — lxml is required for namespace handling and XSD validation.
- **ODM emitter is locked to six element types** in v1: `Study`, `MetaDataVersion`, `StudyEventDef`, `FormDef`, `ItemGroupDef`, `ItemDef`, `CodeList`. If you catch yourself reaching for any other element, stop and reconsider — full ODM compliance is explicitly out of scope.
- **REDCap column names are verbatim** including question marks and `OR` separators. Don't try to "clean them up". REDCap's import parser is picky.
- **Sentinel strings are module-level constants, not inline literals.** Export `NEEDS_REVIEW_SENTINEL = 'NEEDS_REVIEW: draft template, human review required before clinical use'` from a central module (`src/protocol_to_ecrf/utils/constants.py`) and import it into every emitter. Never duplicate the string.

## Platform Gotchas

- **pdfplumber on Windows** may need `pypdfium2` as a transitive dep — let `uv` resolve it. If `uv add pdfplumber` fails, check the traceback for a missing binary wheel and pin `pypdfium2` directly.
- **lxml wheels** ship pre-built for Python 3.13 on all three major platforms — `uv add lxml` should "just work". If it doesn't, installing Visual Studio Build Tools on Windows is the mitigation.
- **`python-docx` ignores page breaks** — it has no real concept of pages. The text extractor (US-003) synthesises page numbers via `paragraphs_per_page = 40` as documented in the DOCX branch.
