"""Protocol version diff — compares two ExtractionResult objects by ProtocolField OID."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from protocol_to_ecrf.models.schemas import ExtractionResult, ProtocolField


class FieldChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    oid: str
    old: ProtocolField
    new: ProtocolField
    reasons: list[str] = Field(default_factory=list)


class ProtocolDiff(BaseModel):
    model_config = ConfigDict(extra="forbid")
    added: list[ProtocolField] = Field(default_factory=list)
    removed: list[ProtocolField] = Field(default_factory=list)
    changed: list[FieldChange] = Field(default_factory=list)


def _flatten_fields(result: ExtractionResult) -> dict[str, ProtocolField]:
    out: dict[str, ProtocolField] = {}
    for form in result.forms:
        for field in form.fields:
            out[field.oid] = field
    return out


def diff_protocols(old: ExtractionResult, new: ExtractionResult) -> ProtocolDiff:
    old_fields = _flatten_fields(old)
    new_fields = _flatten_fields(new)

    added_oids = sorted(new_fields.keys() - old_fields.keys())
    removed_oids = sorted(old_fields.keys() - new_fields.keys())
    common_oids = old_fields.keys() & new_fields.keys()

    added = [new_fields[oid] for oid in added_oids]
    removed = [old_fields[oid] for oid in removed_oids]
    changed: list[FieldChange] = []

    for oid in sorted(common_oids):
        o, n = old_fields[oid], new_fields[oid]
        reasons: list[str] = []
        if o.label != n.label:
            reasons.append(f"label: {o.label!r} -> {n.label!r}")
        if o.data_type != n.data_type:
            reasons.append(f"data_type: {o.data_type} -> {n.data_type}")
        if o.units != n.units:
            reasons.append(f"units: {o.units!r} -> {n.units!r}")
        if o.constraints != n.constraints:
            reasons.append(f"constraints: {o.constraints} -> {n.constraints}")
        if o.codelist_oid != n.codelist_oid:
            reasons.append(f"codelist: {o.codelist_oid} -> {n.codelist_oid}")
        if reasons:
            changed.append(FieldChange(oid=oid, old=o, new=n, reasons=reasons))

    return ProtocolDiff(added=added, removed=removed, changed=changed)


def render_diff_markdown(diff: ProtocolDiff) -> str:
    """Return a human-readable markdown summary of a ProtocolDiff."""
    lines: list[str] = ["# Protocol diff", ""]
    lines.append(f"- **Added**: {len(diff.added)}")
    lines.append(f"- **Removed**: {len(diff.removed)}")
    lines.append(f"- **Changed**: {len(diff.changed)}")
    lines.append("")

    if diff.added:
        lines.append("## Added")
        for f in diff.added:
            lines.append(f"- `{f.oid}` — {f.label} ({f.data_type})")
        lines.append("")

    if diff.removed:
        lines.append("## Removed")
        for f in diff.removed:
            lines.append(f"- `{f.oid}` — {f.label} ({f.data_type})")
        lines.append("")

    if diff.changed:
        lines.append("## Changed")
        for c in diff.changed:
            lines.append(f"- `{c.oid}` — {c.new.label}")
            for reason in c.reasons:
                lines.append(f"  - {reason}")
        lines.append("")

    return "\n".join(lines)
