"""Optional Claude API fallback extractor.

Triggers only when the rule-based extractor under-delivers AND the
`PROTOCOL_TO_ECRF_USE_LLM=true` environment flag is set. Prompts explicitly
forbid fabrication; LLM-sourced fields always get `confidence=0.6` and
`source='llm'` so they are always below the review threshold and flagged
for human review in emitted artifacts.
"""

from __future__ import annotations

import json
import logging
import os
import re
from hashlib import blake2b
from typing import Any

from protocol_to_ecrf.models.schemas import ProtocolField, SourceRef
from protocol_to_ecrf.parsers.sections import Section
from protocol_to_ecrf.utils.constants import MIN_FIELDS_THRESHOLD

logger = logging.getLogger(__name__)

LLM_CONFIDENCE = 0.6
DEFAULT_MODEL = "claude-haiku-4-5-20251001"

_SYSTEM_PROMPT = """You are extracting data capture fields from a clinical trial
protocol section. Return a JSON array where every element has the shape:

  {"label": str, "data_type": "text"|"integer"|"float"|"date"|"radio"|"checkbox"|"scale",
   "units": str|null, "required": bool}

Rules — these are non-negotiable:
1. Only extract fields that are TEXTUALLY present in the source. Do not
   invent fields, types, units, or codelists.
2. If the type is ambiguous, use "text".
3. Return a JSON array. No markdown fences. No prose. No commentary.
4. If nothing is extractable, return an empty array [].
"""


def _parse_json_dict(content: Any) -> list[dict[str, Any]]:
    """Tolerant JSON-array parser matching the auto-apply pattern."""
    if (
        isinstance(content, list)
        and content
        and isinstance(content[0], dict)
        and "text" in content[0]
    ):
        content = "".join(block.get("text", "") for block in content)
    if isinstance(content, str):
        stripped = content.strip()
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            return []
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
    return []


def _stable_oid(label: str) -> str:
    return "IT." + blake2b(label.encode("utf-8"), digest_size=8).hexdigest().upper()


class LlmExtractor:
    """LLM-backed extraction fallback with the canonical llm: Any | None = None shape."""

    def __init__(self, llm: Any | None = None, model: str = DEFAULT_MODEL) -> None:
        self._llm = llm
        self._model = model

    def _get_llm(self) -> Any:
        if self._llm is None:
            self._llm = self._build_default_llm()
        return self._llm

    def _build_default_llm(self) -> Any:
        """Lazy-import the anthropic SDK — offline tests never pay this cost."""
        try:
            from anthropic import Anthropic
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("anthropic SDK not installed") from exc
        return Anthropic()

    @staticmethod
    def should_trigger(rule_field_count: int) -> bool:
        """True iff the env flag is set AND rule-based extraction under-delivered."""
        enabled = os.environ.get("PROTOCOL_TO_ECRF_USE_LLM", "false").lower() == "true"
        return enabled and rule_field_count < MIN_FIELDS_THRESHOLD

    async def extract(self, section: Section) -> list[ProtocolField]:
        if section.name not in {"eligibility", "outcomes"}:
            return []
        try:
            response = await self._get_llm().ainvoke(
                [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": section.text[:8000]},
                ]
            )
        except Exception as e:  # noqa: BLE001 — defensively swallow all LLM failures
            logger.warning("LLM extraction failed: %s", e)
            return []

        content = getattr(response, "content", response)
        raw_fields = _parse_json_dict(content)

        page = section.pages[0] if section.pages else 1
        fields: list[ProtocolField] = []
        seen_oids: set[str] = set()
        for raw in raw_fields:
            label = str(raw.get("label", "")).strip()
            if not label:
                continue
            data_type = raw.get("data_type", "text")
            if data_type not in {"text", "integer", "float", "date", "radio", "checkbox", "scale"}:
                data_type = "text"
            oid = _stable_oid(label)
            if oid in seen_oids:
                continue
            seen_oids.add(oid)
            fields.append(
                ProtocolField(
                    oid=oid,
                    label=label,
                    data_type=data_type,
                    units=raw.get("units") or None,
                    required=bool(raw.get("required", False)),
                    constraints={},
                    codelist_oid=None,
                    confidence=LLM_CONFIDENCE,
                    provenance=SourceRef(page=page, section=section.name, excerpt=label[:400]),
                    source="llm",
                )
            )
        return fields
