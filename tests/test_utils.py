"""Shared test helpers. normalize_odm is load-bearing for golden-file diffs."""

from __future__ import annotations

import re

from lxml import etree

_VOLATILE_ATTRS = {"CreationDateTime", "FileOID", "AsOfDateTime"}


def normalize_odm(xml_bytes: bytes) -> bytes:
    """Strip timestamps / file OIDs and stable-sort attributes on every element.

    Golden-file tests compare the output of this helper, not raw XML bytes,
    so cosmetic differences (attribute order, timestamp drift) do not cause
    false failures.
    """
    root = etree.fromstring(xml_bytes)
    for el in root.iter():
        for attr in list(el.attrib):
            if attr in _VOLATILE_ATTRS:
                del el.attrib[attr]
        # Stable-sort attributes by reassigning in sorted order.
        if el.attrib:
            sorted_items = sorted(el.attrib.items())
            for k in list(el.attrib):
                del el.attrib[k]
            for k, v in sorted_items:
                el.attrib[k] = v
    out = etree.tostring(root, pretty_print=True, xml_declaration=False, encoding="utf-8")
    # Collapse runs of blank lines for deterministic diffs.
    return re.sub(rb"\n\s*\n", b"\n", out)
