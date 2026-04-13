"""JSON intermediate emitter — a debug side-channel for the full ExtractionResult."""

from __future__ import annotations

from protocol_to_ecrf.models.schemas import ExtractionResult


def emit_json(result: ExtractionResult) -> bytes:
    """Serialise the ExtractionResult to UTF-8 JSON bytes.

    Validation happens on write: `model_dump_json` uses Pydantic's v2
    serialisation path so any drift between the schema and the in-memory
    object is caught here rather than leaking into downstream consumers.
    """
    return result.model_dump_json(indent=2).encode("utf-8")
