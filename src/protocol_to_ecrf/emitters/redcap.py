"""REDCap data dictionary CSV emitter.

Output is a UTF-8 CSV with the 18 canonical REDCap columns. Codelist-bound
fields become `radio` with a correctly formatted Choices column. A first-row
`form_notes` field carries the NEEDS_REVIEW sentinel in its Field Annotation.
"""

from __future__ import annotations

import csv
import io
import re

from protocol_to_ecrf.models.schemas import FormDefinition, ProtocolField
from protocol_to_ecrf.terminology.matcher import Codelist
from protocol_to_ecrf.utils.constants import NEEDS_REVIEW_SENTINEL

# The 18 canonical REDCap data-dictionary columns, verbatim.
REDCAP_COLUMNS = [
    "Variable / Field Name",
    "Form Name",
    "Section Header",
    "Field Type",
    "Field Label",
    "Choices, Calculations, OR Slider Labels",
    "Field Note",
    "Text Validation Type OR Show Slider Number",
    "Text Validation Min",
    "Text Validation Max",
    "Identifier?",
    "Branching Logic (Show field only if...)",
    "Required Field?",
    "Custom Alignment",
    "Question Number (surveys only)",
    "Matrix Group Name",
    "Matrix Ranking?",
    "Field Annotation",
]

_NON_ALNUM = re.compile(r"[^a-z0-9_]+")


def _variable_name(label: str) -> str:
    """Deterministic snake_case variable name ≤26 chars."""
    lower = label.lower()
    collapsed = _NON_ALNUM.sub("_", lower).strip("_")
    # Ensure we don't start with a digit (REDCap rule).
    if collapsed and collapsed[0].isdigit():
        collapsed = "f_" + collapsed
    return (collapsed or "field")[:26]


def _field_type(field: ProtocolField) -> str:
    if field.codelist_oid:
        return "radio"
    if field.data_type in {"integer", "float"}:
        return "text"  # REDCap uses 'text' with validation type for numbers
    if field.data_type == "date":
        return "text"
    if field.data_type == "checkbox":
        return "checkbox"
    if field.data_type == "scale":
        return "slider"
    return "text"


def _validation_type(field: ProtocolField) -> str:
    if field.data_type == "integer":
        return "integer"
    if field.data_type == "float":
        return "number"
    if field.data_type == "date":
        return "date_ymd"
    return ""


def _choices_for_codelist(codelist: Codelist) -> str:
    """REDCap choices format: `1, Male | 2, Female | 3, Other`."""
    return " | ".join(f"{i + 1}, {code.decode}" for i, code in enumerate(codelist.codes))


def emit_redcap(
    form: FormDefinition,
    fields: list[ProtocolField],
    codelists: list[Codelist],
) -> bytes:
    """Return a UTF-8 CSV byte string with the 18 canonical REDCap columns."""
    codelist_by_oid = {cl.oid: cl for cl in codelists}

    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=REDCAP_COLUMNS, quoting=csv.QUOTE_MINIMAL)
    writer.writeheader()

    form_name = _variable_name(form.name)

    # Sentinel row — a synthetic form_notes field so the sentinel is visible
    # the moment a reviewer opens the CSV.
    writer.writerow(
        {
            "Variable / Field Name": "form_notes",
            "Form Name": form_name,
            "Section Header": "",
            "Field Type": "notes",
            "Field Label": "Form notes — draft template",
            "Choices, Calculations, OR Slider Labels": "",
            "Field Note": "",
            "Text Validation Type OR Show Slider Number": "",
            "Text Validation Min": "",
            "Text Validation Max": "",
            "Identifier?": "",
            "Branching Logic (Show field only if...)": "",
            "Required Field?": "",
            "Custom Alignment": "",
            "Question Number (surveys only)": "",
            "Matrix Group Name": "",
            "Matrix Ranking?": "",
            "Field Annotation": NEEDS_REVIEW_SENTINEL,
        }
    )

    for field in fields:
        codelist = codelist_by_oid.get(field.codelist_oid) if field.codelist_oid else None
        choices = _choices_for_codelist(codelist) if codelist else ""
        annotation = "@NEEDS_REVIEW" if field.needs_human_review else ""
        constraints = field.constraints or {}

        writer.writerow(
            {
                "Variable / Field Name": _variable_name(field.label),
                "Form Name": form_name,
                "Section Header": field.provenance.section,
                "Field Type": _field_type(field),
                "Field Label": field.label,
                "Choices, Calculations, OR Slider Labels": choices,
                "Field Note": field.units or "",
                "Text Validation Type OR Show Slider Number": _validation_type(field),
                "Text Validation Min": str(constraints.get("min", "")),
                "Text Validation Max": str(constraints.get("max", "")),
                "Identifier?": "",
                "Branching Logic (Show field only if...)": "",
                "Required Field?": "y" if field.required else "",
                "Custom Alignment": "",
                "Question Number (surveys only)": "",
                "Matrix Group Name": "",
                "Matrix Ranking?": "",
                "Field Annotation": annotation,
            }
        )

    return buffer.getvalue().encode("utf-8")
