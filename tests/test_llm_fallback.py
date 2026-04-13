"""US-013 — LLM fallback extractor tests (stub LLM, no real API calls)."""

import os
from dataclasses import dataclass, field
from typing import Any

import pytest

from protocol_to_ecrf.parsers.llm_extractor import LLM_CONFIDENCE, LlmExtractor
from protocol_to_ecrf.parsers.sections import Section


@dataclass
class _StubMessage:
    content: Any


@dataclass
class _StubLLM:
    """Mirror of auto-apply-job-engine's _StubLLM test shape."""

    canned: str
    calls: list[list[Any]] = field(default_factory=list)

    async def ainvoke(self, messages: list[Any]) -> _StubMessage:
        self.calls.append(messages)
        return _StubMessage(content=self.canned)


@pytest.mark.llm
async def test_stub_llm_drives_extractor() -> None:
    canned = '[{"label": "ECOG performance status", "data_type": "integer", "units": null, "required": true}]'
    stub = _StubLLM(canned=canned)
    extractor = LlmExtractor(llm=stub)

    section = Section(
        name="eligibility",
        pages=[3],
        text="Inclusion Criteria\nECOG performance status 0 or 1.",
    )
    fields = await extractor.extract(section)

    assert len(fields) == 1
    assert fields[0].label == "ECOG performance status"
    assert fields[0].source == "llm"
    assert fields[0].confidence == LLM_CONFIDENCE
    assert fields[0].needs_human_review is True  # confidence 0.6 < 0.8 threshold
    # Prompt assertions.
    assert len(stub.calls) == 1
    system_msg = stub.calls[0][0]["content"]
    assert "Only extract fields" in system_msg
    assert "Do not" in system_msg and "invent" in system_msg


@pytest.mark.llm
async def test_returns_empty_when_llm_yields_empty_array() -> None:
    stub = _StubLLM(canned="[]")
    extractor = LlmExtractor(llm=stub)
    section = Section(name="eligibility", pages=[1], text="no fields here")
    fields = await extractor.extract(section)
    assert fields == []


@pytest.mark.llm
async def test_returns_empty_on_malformed_llm_json() -> None:
    stub = _StubLLM(canned="not-json-at-all")
    extractor = LlmExtractor(llm=stub)
    section = Section(name="eligibility", pages=[1], text="body")
    assert await extractor.extract(section) == []


@pytest.mark.llm
async def test_wrong_section_returns_empty_without_calling_llm() -> None:
    stub = _StubLLM(canned="[]")
    extractor = LlmExtractor(llm=stub)
    section = Section(name="visit_schedule", pages=[1], text="Visit 1")
    assert await extractor.extract(section) == []
    assert stub.calls == []


def test_should_trigger_obeys_env_flag_and_threshold() -> None:
    # Defaults: off.
    os.environ.pop("PROTOCOL_TO_ECRF_USE_LLM", None)
    assert not LlmExtractor.should_trigger(rule_field_count=0)
    # Enabled + under threshold → trigger.
    os.environ["PROTOCOL_TO_ECRF_USE_LLM"] = "true"
    try:
        assert LlmExtractor.should_trigger(rule_field_count=0)
        assert LlmExtractor.should_trigger(rule_field_count=3)
        # Over the MIN_FIELDS_THRESHOLD default (5) → don't trigger.
        assert not LlmExtractor.should_trigger(rule_field_count=10)
    finally:
        os.environ.pop("PROTOCOL_TO_ECRF_USE_LLM")
