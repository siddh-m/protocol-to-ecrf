"""OpenClinica-compatible ODM-XML 1.3.2 emitter.

Locked to a SIX-element subset for v1:
    Study, MetaDataVersion, StudyEventDef, FormDef, ItemGroupDef, ItemDef, CodeList

Full CDISC ODM compliance (audit trails, clinical data, admin data, reference
data) is explicitly out of scope. See README "Limitations".
"""

from __future__ import annotations

from lxml import etree

from protocol_to_ecrf.models.schemas import FormDefinition, ProtocolField, StudyMetadata
from protocol_to_ecrf.terminology.matcher import Codelist
from protocol_to_ecrf.utils.constants import NEEDS_REVIEW_SENTINEL

ODM_NS = "http://www.cdisc.org/ns/odm/v1.3"
NSMAP = {None: ODM_NS}

# Map our internal DataType to ODM ItemDef DataType attribute.
_DATA_TYPE_MAP = {
    "text": "text",
    "integer": "integer",
    "float": "float",
    "date": "date",
    "radio": "text",
    "checkbox": "boolean",
    "scale": "integer",
}


def _qn(local: str) -> str:
    return f"{{{ODM_NS}}}{local}"


def emit_odm(
    form: FormDefinition,
    fields: list[ProtocolField],
    codelists: list[Codelist],
    study: StudyMetadata,
) -> bytes:
    """Return a UTF-8 encoded ODM-XML byte string for the given form.

    Deterministic: same input → byte-identical output. No timestamps inside
    the document besides the FileOID, which is stripped by normalize_odm in
    tests so golden-file comparisons stay stable.
    """
    root = etree.Element(
        _qn("ODM"),
        nsmap=NSMAP,
        attrib={
            "FileOID": f"FILE.{study.study_oid}",
            "FileType": "Snapshot",
            "ODMVersion": "1.3.2",
        },
    )

    study_el = etree.SubElement(root, _qn("Study"), attrib={"OID": study.study_oid})
    gv = etree.SubElement(study_el, _qn("GlobalVariables"))
    etree.SubElement(gv, _qn("StudyName")).text = study.short_title
    etree.SubElement(
        gv, _qn("StudyDescription")
    ).text = f"{NEEDS_REVIEW_SENTINEL} | protocol_id={study.protocol_id} version={study.version}"
    etree.SubElement(gv, _qn("ProtocolName")).text = study.protocol_id

    metadata = etree.SubElement(
        study_el,
        _qn("MetaDataVersion"),
        attrib={
            "OID": f"MDV.{study.study_oid}.v1",
            "Name": f"{study.short_title} — metadata v1",
        },
    )

    # StudyEventDef wrapping the form.
    event_oid = f"SE.{form.oid}"
    event = etree.SubElement(
        metadata,
        _qn("StudyEventDef"),
        attrib={
            "OID": event_oid,
            "Name": form.name,
            "Repeating": "No",
            "Type": "Scheduled",
        },
    )
    etree.SubElement(event, _qn("FormRef"), attrib={"FormOID": form.oid, "Mandatory": "Yes"})

    # FormDef with NEEDS_REVIEW annotation.
    form_el = etree.SubElement(
        metadata,
        _qn("FormDef"),
        attrib={"OID": form.oid, "Name": form.name, "Repeating": "No"},
    )
    ig_oid = f"IG.{form.oid}"
    etree.SubElement(
        form_el,
        _qn("ItemGroupRef"),
        attrib={"ItemGroupOID": ig_oid, "Mandatory": "Yes"},
    )
    annotation = etree.SubElement(form_el, _qn("Annotation"), attrib={"SeqNum": "1"})
    etree.SubElement(annotation, _qn("Comment")).text = NEEDS_REVIEW_SENTINEL

    # ItemGroupDef referencing every field by OID.
    ig = etree.SubElement(
        metadata,
        _qn("ItemGroupDef"),
        attrib={
            "OID": ig_oid,
            "Name": f"{form.name} items",
            "Repeating": "No",
        },
    )
    for i, field in enumerate(fields, start=1):
        etree.SubElement(
            ig,
            _qn("ItemRef"),
            attrib={
                "ItemOID": field.oid,
                "OrderNumber": str(i),
                "Mandatory": "Yes" if field.required else "No",
            },
        )

    # ItemDef per field.
    for field in fields:
        item = etree.SubElement(
            metadata,
            _qn("ItemDef"),
            attrib={
                "OID": field.oid,
                "Name": field.label[:30],
                "DataType": _DATA_TYPE_MAP.get(field.data_type, "text"),
            },
        )
        question = etree.SubElement(item, _qn("Question"))
        tt = etree.SubElement(
            question,
            _qn("TranslatedText"),
            attrib={"{http://www.w3.org/XML/1998/namespace}lang": "en"},
        )
        tt.text = field.label
        if field.codelist_oid:
            etree.SubElement(
                item,
                _qn("CodeListRef"),
                attrib={"CodeListOID": field.codelist_oid},
            )
        if field.needs_human_review:
            etree.SubElement(
                item,
                _qn("Alias"),
                attrib={"Context": "internal", "Name": "needs_review"},
            )

    # CodeLists (one per bound codelist).
    referenced_oids = {f.codelist_oid for f in fields if f.codelist_oid}
    for cl in codelists:
        if cl.oid not in referenced_oids:
            continue
        cl_el = etree.SubElement(
            metadata,
            _qn("CodeList"),
            attrib={"OID": cl.oid, "Name": cl.name, "DataType": "text"},
        )
        for item_code in cl.codes:
            cli = etree.SubElement(
                cl_el,
                _qn("CodeListItem"),
                attrib={"CodedValue": item_code.code},
            )
            decode_el = etree.SubElement(cli, _qn("Decode"))
            dtt = etree.SubElement(
                decode_el,
                _qn("TranslatedText"),
                attrib={"{http://www.w3.org/XML/1998/namespace}lang": "en"},
            )
            dtt.text = item_code.decode
            if item_code.nci_concept_id:
                etree.SubElement(
                    cli,
                    _qn("Alias"),
                    attrib={"Context": "CDISC-CT", "Name": item_code.nci_concept_id},
                )

    return etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="UTF-8")
