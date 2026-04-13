"""Shared LLM retry envelope.

Every service that calls an LLM goes through `llm_ainvoke` so the project-wide
retry policy lives in one place. Mirrors the pattern from auto-apply-job-engine.
"""

from __future__ import annotations

from typing import Any

import tenacity


async def llm_ainvoke(llm: Any, messages: list[Any]) -> Any:
    """Call `llm.ainvoke(messages)` with a shared exponential-backoff retry.

    The retry policy: 3 attempts, exponential backoff from 1s to 10s, reraise
    on final failure so the caller can log and return None without crashing.
    """
    async for attempt in tenacity.AsyncRetrying(
        stop=tenacity.stop_after_attempt(3),
        wait=tenacity.wait_exponential(multiplier=1, min=1, max=10),
        reraise=True,
    ):
        with attempt:
            return await llm.ainvoke(messages)
    raise RuntimeError("unreachable — AsyncRetrying always enters the block at least once")
