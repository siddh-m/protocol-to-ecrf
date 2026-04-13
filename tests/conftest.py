"""Shared test configuration — marker-based skips + parametrised protocol fixture."""

from __future__ import annotations

from pathlib import Path

import pytest

SYNTHETIC_DIR = (
    Path(__file__).resolve().parent / "fixtures" / "protocols" / "synthetic"
)

_SKIP_UNLESS_REQUESTED = {"network", "llm", "smoke"}


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Auto-skip marker-gated tests unless explicitly requested on the CLI.

    A test with `@pytest.mark.network` runs only when `-m network` (or a
    similar marker expression) is passed. The same rule applies to `llm`
    and `smoke`. This keeps `uv run pytest` offline-safe and free by default.
    """
    requested = config.getoption("-m") or ""
    for item in items:
        for marker in _SKIP_UNLESS_REQUESTED:
            if marker in item.keywords and marker not in requested:
                item.add_marker(pytest.mark.skip(reason=f"skipped unless -m {marker} is passed"))
                break


@pytest.fixture(
    params=[
        "minimal_oncology.docx",
        "phase2_cardio.docx",
        "paediatric_rct.docx",
    ]
)
def protocol_fixture(request: pytest.FixtureRequest) -> Path:
    """Yield each synthetic protocol fixture in turn."""
    path = SYNTHETIC_DIR / request.param
    if not path.exists():
        pytest.skip(f"fixture missing: {path} — run scripts/build_fixtures.py")
    return path
