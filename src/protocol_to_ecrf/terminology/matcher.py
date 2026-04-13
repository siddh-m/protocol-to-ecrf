"""Controlled terminology catalogue loader and CodelistMatcher.

The catalogue is a bundled JSON under `catalogue.json` in this package. The
matcher uses label-substring hints first, then a Jaccard-similarity fallback
across enum candidate values.
"""

from __future__ import annotations

import json
from functools import lru_cache
from importlib.resources import files
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

JACCARD_THRESHOLD = 0.6


class CodeItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    decode: str
    nci_concept_id: str | None = None


class Codelist(BaseModel):
    model_config = ConfigDict(extra="forbid")
    oid: str
    name: str
    source: str
    version: str
    label_hints: list[str] = Field(default_factory=list)
    codes: list[CodeItem]


class Catalogue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str
    codelists: list[Codelist]


@lru_cache(maxsize=1)
def load_catalogue() -> Catalogue:
    """Load and validate the bundled catalogue.json."""
    resource = files("protocol_to_ecrf.terminology") / "catalogue.json"
    raw: dict[str, Any] = json.loads(resource.read_text(encoding="utf-8"))
    return Catalogue.model_validate(raw)


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class CodelistMatcher:
    """Resolve a field label (and optional enum candidates) to a Codelist OID."""

    def __init__(self, catalogue: Catalogue | None = None) -> None:
        self.catalogue = catalogue or load_catalogue()

    def match(
        self,
        field_label: str,
        enum_candidates: list[str] | None = None,
    ) -> Codelist | None:
        """Return the best-matching Codelist, or None."""
        label_lower = field_label.lower().strip()
        # Label-hint pass — strongest signal.
        for codelist in self.catalogue.codelists:
            for hint in codelist.label_hints:
                if hint in label_lower:
                    return codelist
        # Jaccard fallback against candidate values.
        if enum_candidates:
            lower_candidates = {c.lower().strip() for c in enum_candidates if c}
            best: tuple[float, Codelist | None] = (0.0, None)
            for codelist in self.catalogue.codelists:
                decodes = {c.decode.lower() for c in codelist.codes}
                score = _jaccard(lower_candidates, decodes)
                if score > best[0]:
                    best = (score, codelist)
            if best[0] >= JACCARD_THRESHOLD:
                return best[1]
        return None
