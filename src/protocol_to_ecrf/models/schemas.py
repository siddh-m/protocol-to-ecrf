"""Pydantic v2 schemas for the clinical data model."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from protocol_to_ecrf.utils.constants import CONFIDENCE_REVIEW_THRESHOLD

DataType = Literal["text", "integer", "float", "date", "radio", "checkbox", "scale"]
FieldSource = Literal["rule", "llm"]
SectionName = Literal["visit_schedule", "eligibility", "outcomes", "ae_reporting", "other"]


class SourceRef(BaseModel):
    """Provenance back to the source protocol document."""

    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1, description="1-indexed page number")
    section: str
    excerpt: str = Field(max_length=400)


class StudyMetadata(BaseModel):
    """Top-level trial metadata."""

    model_config = ConfigDict(extra="forbid")

    study_oid: str
    short_title: str
    protocol_id: str
    version: str
    sponsor: str | None = None


class ProtocolField(BaseModel):
    """A single data collection field extracted from a protocol section."""

    # extra='ignore' because the computed `needs_human_review` field is dumped
    # into JSON for downstream consumers but is recomputed on reload.
    model_config = ConfigDict(extra="ignore")

    oid: str
    label: str
    data_type: DataType
    units: str | None = None
    required: bool = False
    constraints: dict[str, Any] = Field(default_factory=dict)
    codelist_oid: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    provenance: SourceRef
    source: FieldSource

    @computed_field  # type: ignore[prop-decorator]
    @property
    def needs_human_review(self) -> bool:
        """True whenever confidence is below the safety threshold."""
        return self.confidence < CONFIDENCE_REVIEW_THRESHOLD


class EligibilityCriterion(BaseModel):
    """One inclusion or exclusion criterion from the protocol."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["inclusion", "exclusion"]
    text: str
    provenance: SourceRef


class VisitSchedule(BaseModel):
    """Parsed Schedule of Assessments table."""

    model_config = ConfigDict(extra="forbid")

    visits: list[str] = Field(default_factory=list)
    assessments: list[str] = Field(default_factory=list)
    cells: list[list[bool]] = Field(default_factory=list)
    source_pages: list[int] = Field(default_factory=list)


class FormDefinition(BaseModel):
    """A single eCRF form definition ready for emission."""

    model_config = ConfigDict(extra="forbid")

    oid: str
    name: str
    fields: list[ProtocolField] = Field(default_factory=list)


class ExtractionResult(BaseModel):
    """Top-level extraction result produced by the parse pipeline."""

    model_config = ConfigDict(extra="forbid")

    study: StudyMetadata
    forms: list[FormDefinition] = Field(default_factory=list)
    eligibility: list[EligibilityCriterion] = Field(default_factory=list)
    visit_schedule: VisitSchedule | None = None
    status: Literal["draft-needs-review"] = "draft-needs-review"
