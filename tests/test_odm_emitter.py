"""US-009 — ODM emitter structural and determinism tests."""

from lxml import etree

from protocol_to_ecrf.emitters.odm import ODM_NS, emit_odm
from protocol_to_ecrf.models.schemas import (
    FormDefinition,
    ProtocolField,
    SourceRef,
    StudyMetadata,
)
from protocol_to_ecrf.terminology.matcher import CodeItem, Codelist


def _make_study() -> StudyMetadata:
    return StudyMetadata(
        study_oid="S.DEMO",
        short_title="Demo Study",
        protocol_id="DEMO-001",
        version="1.0",
    )


def _make_field(oid: str, label: str, confidence: float = 0.9) -> ProtocolField:
    return ProtocolField(
        oid=oid,
        label=label,
        data_type="integer",
        units="years",
        required=True,
        constraints={"min": 18, "max": 99},
        codelist_oid=None,
        confidence=confidence,
        provenance=SourceRef(page=1, section="eligibility", excerpt=label),
        source="rule",
    )


def _make_yes_no_codelist() -> Codelist:
    return Codelist(
        oid="CL.YES_NO",
        name="Yes/No Response",
        source="internal",
        version="1.0",
        label_hints=["yes/no"],
        codes=[
            CodeItem(code="Y", decode="Yes", nci_concept_id="C49488"),
            CodeItem(code="N", decode="No", nci_concept_id="C49487"),
        ],
    )


def _parse(xml_bytes: bytes) -> etree._Element:
    return etree.fromstring(xml_bytes)


def test_emitter_produces_only_six_element_types_plus_structural() -> None:
    """The emitted document must use only the allowed element type set."""
    allowed = {
        "ODM",
        "Study",
        "GlobalVariables",
        "StudyName",
        "StudyDescription",
        "ProtocolName",
        "MetaDataVersion",
        "StudyEventDef",
        "FormRef",
        "FormDef",
        "ItemGroupRef",
        "Annotation",
        "Comment",
        "ItemGroupDef",
        "ItemRef",
        "ItemDef",
        "Question",
        "TranslatedText",
        "CodeListRef",
        "Alias",
        "CodeList",
        "CodeListItem",
        "Decode",
    }
    xml = emit_odm(
        form=FormDefinition(oid="F.DEMO", name="Demographics", fields=[]),
        fields=[_make_field("IT.AGE", "Age at screening")],
        codelists=[],
        study=_make_study(),
    )
    root = _parse(xml)
    seen = {etree.QName(el.tag).localname for el in root.iter()}
    extras = seen - allowed
    assert not extras, f"Unexpected element types emitted: {extras}"


def test_needs_review_annotation_present_on_every_form() -> None:
    xml = emit_odm(
        form=FormDefinition(oid="F.DEMO", name="Demographics", fields=[]),
        fields=[_make_field("IT.AGE", "Age at screening")],
        codelists=[],
        study=_make_study(),
    )
    root = _parse(xml)
    comments = root.findall(f".//{{{ODM_NS}}}Annotation/{{{ODM_NS}}}Comment")
    assert len(comments) == 1
    assert "NEEDS_REVIEW" in (comments[0].text or "")


def test_low_confidence_field_carries_needs_review_alias() -> None:
    low = _make_field("IT.HISTORY", "Prior treatment history", confidence=0.6)
    xml = emit_odm(
        form=FormDefinition(oid="F.DEMO", name="Demographics", fields=[]),
        fields=[low],
        codelists=[],
        study=_make_study(),
    )
    root = _parse(xml)
    aliases = root.findall(f".//{{{ODM_NS}}}ItemDef/{{{ODM_NS}}}Alias")
    assert any(a.attrib.get("Name") == "needs_review" for a in aliases)


def test_codelist_emitted_only_when_referenced() -> None:
    field_with_cl = ProtocolField(
        oid="IT.SEX",
        label="Sex at birth",
        data_type="radio",
        units=None,
        required=True,
        constraints={},
        codelist_oid="CL.YES_NO",
        confidence=0.9,
        provenance=SourceRef(page=1, section="eligibility", excerpt="sex"),
        source="rule",
    )
    xml = emit_odm(
        form=FormDefinition(oid="F.DEMO", name="Demographics", fields=[]),
        fields=[field_with_cl],
        codelists=[_make_yes_no_codelist()],
        study=_make_study(),
    )
    root = _parse(xml)
    codelists = root.findall(f".//{{{ODM_NS}}}CodeList")
    assert len(codelists) == 1
    assert codelists[0].attrib["OID"] == "CL.YES_NO"
    # NCI concept ID alias.
    aliases = codelists[0].findall(f".//{{{ODM_NS}}}Alias")
    assert any(a.attrib.get("Context") == "CDISC-CT" for a in aliases)


def test_determinism_same_input_same_output() -> None:
    args = dict(
        form=FormDefinition(oid="F.DEMO", name="Demographics", fields=[]),
        fields=[_make_field("IT.AGE", "Age"), _make_field("IT.HEIGHT", "Height")],
        codelists=[],
        study=_make_study(),
    )
    a = emit_odm(**args)  # type: ignore[arg-type]
    b = emit_odm(**args)  # type: ignore[arg-type]
    assert a == b


def test_form_def_references_item_group_and_items() -> None:
    fields = [_make_field(f"IT.F{i}", f"field {i}") for i in range(3)]
    xml = emit_odm(
        form=FormDefinition(oid="F.DEMO", name="Demographics", fields=[]),
        fields=fields,
        codelists=[],
        study=_make_study(),
    )
    root = _parse(xml)
    form_def = root.find(f".//{{{ODM_NS}}}FormDef")
    assert form_def is not None
    ig_ref = form_def.find(f"{{{ODM_NS}}}ItemGroupRef")
    assert ig_ref is not None and ig_ref.attrib["ItemGroupOID"] == "IG.F.DEMO"
    item_refs = root.findall(f".//{{{ODM_NS}}}ItemGroupDef/{{{ODM_NS}}}ItemRef")
    assert len(item_refs) == 3
