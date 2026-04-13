# Ralph Agent Instructions

You are an autonomous coding agent working on the `protocol-to-ecrf` project.

## Your Task

1. Read the PRD at `prd.json` (in the same directory as this file)
2. Read the progress log at `progress.txt` (check the Codebase Patterns section first)
3. Check you're on the correct branch from PRD `branchName`. If not, check it out or create from main.
4. Pick the **highest priority** user story where `passes: false`
5. Implement that single user story
6. Run quality checks (ruff + pytest)
7. Update CLAUDE.md if you discover reusable patterns (see below)
8. If checks pass, commit ALL changes with message: `feat: [Story ID] - [Story Title]`
9. Update the PRD to set `passes: true` for the completed story
10. Append your progress to `progress.txt`

## Progress Report Format

APPEND to `progress.txt` (never replace, always append):

```
## [Date/Time] - [Story ID]
- What was implemented
- Files changed
- **Learnings for future iterations:**
  - Patterns discovered (e.g. "this codebase uses X for Y")
  - Gotchas encountered (e.g. "don't forget to update Z when changing W")
  - Useful context (e.g. "the codelist matcher lives in X")
---
```

The learnings section is critical — it helps future iterations avoid repeating mistakes and understand the codebase better.

## Consolidate Patterns

If you discover a **reusable pattern** that future iterations should know, add it to the `## Codebase Patterns` section at the TOP of `progress.txt`. This section consolidates the most important learnings and is read at the start of every iteration. Only add patterns that are **general and reusable**, not story-specific details.

## Update CLAUDE.md

Before committing, check if edited files have learnings worth preserving in `CLAUDE.md`:

1. Identify directories with edited files
2. Add valuable learnings: API patterns, gotchas, non-obvious requirements, testing approaches, configuration requirements
3. Do NOT add story-specific implementation details or information already in progress.txt

## Quality Requirements

- ALL commits must pass quality checks
- Do NOT commit broken code
- Keep changes focused and minimal
- Follow existing code patterns

## Python Quality Checks

For this project, run these checks before committing:

```bash
uv run ruff check src/
uv run ruff format --check src/
uv run pytest -m "not network and not llm and not smoke"
```

## Safety Requirements

This project generates draft clinical Case Report Form templates from protocol documents. The following rules are **non-negotiable** and must be enforced in code, not just in documentation:

1. **Outputs are always draft.** Every emitted artifact (ODM-XML, REDCap CSV, JSON intermediate) must carry a visible `NEEDS_REVIEW` sentinel. The CLI must print a prominent safety banner on stderr on every run unless explicitly suppressed with `--quiet`. No flag, environment variable, or configuration option may remove this banner from CI or production use.

2. **Low-confidence fields must be flagged.** Any `ProtocolField` with `confidence < 0.8` must be surfaced as `needs_human_review=True` in the Pydantic model AND in every emitted artifact (ODM `<Alias Context='internal' Name='needs_review'/>`, REDCap `@NEEDS_REVIEW` annotation). Round-trip validators must assert this propagation on every run.

3. **LLM fallback must never fabricate.** The optional Claude API extractor (`src/protocol_to_ecrf/parsers/llm_extractor.py`) must use a system prompt that explicitly forbids inventing fields, types, units, or codelists that are not textually present in the source protocol. LLM-sourced fields are always assigned `confidence=0.6` and `source='llm'`, below the 0.8 review threshold, so they are always flagged for review.

4. **Round-trip validation must pass or the CLI exits non-zero.** The CLI must exit with code 2 when the round-trip validator detects any parity violation between extracted fields and emitted artifacts. This is the final safety gate — a reviewer must never be handed an invalidated CRF.

These rules appear verbatim in `README.md` "Safety Posture" and are the contract Ralph enforces in code.

## Stop Condition

After completing a user story, check if ALL stories have `passes: true`.

If ALL stories are complete and passing, reply with:

<promise>COMPLETE</promise>

If there are still stories with `passes: false`, end your response normally — another iteration will pick up the next story.

## Important

- Work on ONE story per iteration
- Commit frequently
- Keep CI green
- Read the Codebase Patterns section in `progress.txt` before starting
