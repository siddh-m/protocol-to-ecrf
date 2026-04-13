// Vanilla JS ODM-XML → HTML form renderer.
// No build step, no dependencies. Opens from file:// or via python -m http.server.

const ODM_NS = "http://www.cdisc.org/ns/odm/v1.3";

function setStatus(text, isError) {
  const el = document.getElementById("status");
  el.textContent = text;
  el.className = "status" + (isError ? " error" : "");
}

function qsa(parent, tag) {
  return Array.from(parent.getElementsByTagNameNS(ODM_NS, tag));
}

function qs(parent, tag) {
  return qsa(parent, tag)[0] || null;
}

function textOf(el) {
  return el ? el.textContent.trim() : "";
}

function parseCodelists(metadata) {
  const codelists = {};
  qsa(metadata, "CodeList").forEach((cl) => {
    const oid = cl.getAttribute("OID");
    codelists[oid] = {
      name: cl.getAttribute("Name"),
      items: qsa(cl, "CodeListItem").map((item) => ({
        code: item.getAttribute("CodedValue"),
        decode: textOf(qs(qs(item, "Decode"), "TranslatedText")),
      })),
    };
  });
  return codelists;
}

function parseItems(metadata) {
  const items = {};
  qsa(metadata, "ItemDef").forEach((el) => {
    const oid = el.getAttribute("OID");
    const question = qs(el, "Question");
    const translated = question ? qs(question, "TranslatedText") : null;
    const codelistRef = qs(el, "CodeListRef");
    const needsReview = qsa(el, "Alias").some(
      (a) => a.getAttribute("Name") === "needs_review"
    );
    items[oid] = {
      oid,
      label: translated ? textOf(translated) : el.getAttribute("Name"),
      dataType: el.getAttribute("DataType"),
      codelistOid: codelistRef ? codelistRef.getAttribute("CodeListOID") : null,
      needsReview,
    };
  });
  return items;
}

function buildField(item, codelists) {
  const wrapper = document.createElement("div");
  wrapper.className = "field";
  const label = document.createElement("label");
  label.textContent = item.label;
  if (item.needsReview) {
    const banner = document.createElement("span");
    banner.className = "review-banner";
    banner.textContent = "NEEDS HUMAN REVIEW";
    label.appendChild(banner);
  }
  wrapper.appendChild(label);

  let input;
  if (item.codelistOid && codelists[item.codelistOid]) {
    const group = document.createElement("div");
    group.className = "radio-group";
    codelists[item.codelistOid].items.forEach((choice) => {
      const lbl = document.createElement("label");
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = item.oid;
      radio.value = choice.code;
      lbl.appendChild(radio);
      lbl.appendChild(document.createTextNode(" " + choice.decode));
      group.appendChild(lbl);
    });
    input = group;
  } else if (item.dataType === "integer" || item.dataType === "float") {
    input = document.createElement("input");
    input.type = "number";
    if (item.dataType === "float") input.step = "any";
  } else if (item.dataType === "date") {
    input = document.createElement("input");
    input.type = "date";
  } else if (item.dataType === "boolean") {
    input = document.createElement("input");
    input.type = "checkbox";
  } else {
    input = document.createElement("input");
    input.type = "text";
  }
  wrapper.appendChild(input);
  return wrapper;
}

function renderDoc(xml) {
  const forms = document.getElementById("forms");
  forms.innerHTML = "";
  const doc = new DOMParser().parseFromString(xml, "text/xml");
  const parseError = doc.getElementsByTagName("parsererror")[0];
  if (parseError) {
    setStatus("Failed to parse XML: " + parseError.textContent, true);
    return;
  }
  const metadata = doc.getElementsByTagNameNS(ODM_NS, "MetaDataVersion")[0];
  if (!metadata) {
    setStatus("No MetaDataVersion element found", true);
    return;
  }
  const codelists = parseCodelists(metadata);
  const items = parseItems(metadata);

  const formDefs = qsa(metadata, "FormDef");
  if (formDefs.length === 0) {
    setStatus("No FormDef elements found", true);
    return;
  }

  formDefs.forEach((form) => {
    const card = document.createElement("div");
    card.className = "form-card";
    const h2 = document.createElement("h2");
    h2.textContent = form.getAttribute("Name") || form.getAttribute("OID");
    card.appendChild(h2);

    const annotation = qs(form, "Annotation");
    if (annotation) {
      const notes = document.createElement("div");
      notes.className = "form-notes";
      const comment = qs(annotation, "Comment");
      notes.textContent = comment ? textOf(comment) : "";
      card.appendChild(notes);
    }

    const itemGroupRef = qs(form, "ItemGroupRef");
    if (itemGroupRef) {
      const igOid = itemGroupRef.getAttribute("ItemGroupOID");
      const itemGroup = qsa(metadata, "ItemGroupDef").find(
        (ig) => ig.getAttribute("OID") === igOid
      );
      if (itemGroup) {
        qsa(itemGroup, "ItemRef").forEach((ref) => {
          const item = items[ref.getAttribute("ItemOID")];
          if (item) card.appendChild(buildField(item, codelists));
        });
      }
    }
    forms.appendChild(card);
  });

  setStatus(
    "Rendered " + formDefs.length + " form(s) with " + Object.keys(items).length + " field(s)."
  );
}

async function loadFromPath(path) {
  setStatus("Loading " + path + "...");
  try {
    const response = await fetch(path);
    if (!response.ok) throw new Error("HTTP " + response.status);
    const xml = await response.text();
    renderDoc(xml);
  } catch (err) {
    setStatus(
      "Failed to fetch (browsers block file:// fetch — run `python -m http.server`): " + err.message,
      true
    );
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("load-btn");
  const input = document.getElementById("odm-path");
  btn.addEventListener("click", () => loadFromPath(input.value));
  loadFromPath(input.value);
});
