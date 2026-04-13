"""US-003 — document text extractor tests."""

from pathlib import Path

import pytest
from docx import Document

from protocol_to_ecrf.parsers.text import (
    PARAGRAPHS_PER_PAGE,
    SUPPORTED_SUFFIXES,
    Page,
    extract_text,
)


def test_supported_suffixes_cover_pdf_and_docx() -> None:
    assert SUPPORTED_SUFFIXES == {".pdf", ".docx"}


def test_missing_file_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        extract_text(tmp_path / "nope.pdf")


def test_unsupported_suffix_raises_value_error(tmp_path: Path) -> None:
    p = tmp_path / "proto.txt"
    p.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported extension"):
        extract_text(p)


def test_docx_synthesises_page_numbers(tmp_path: Path) -> None:
    doc = Document()
    # Write PARAGRAPHS_PER_PAGE * 2 + 5 paragraphs → expect 3 synthesised pages.
    total = PARAGRAPHS_PER_PAGE * 2 + 5
    for i in range(total):
        doc.add_paragraph(f"paragraph {i}")
    path = tmp_path / "sample.docx"
    doc.save(str(path))

    pages = extract_text(path)
    assert len(pages) == 3
    assert [p.number for p in pages] == [1, 2, 3]
    assert all(isinstance(p, Page) for p in pages)
    # First page should contain the first paragraph.
    assert "paragraph 0" in pages[0].text
    # Last page carries the overflow paragraphs.
    assert "paragraph " + str(total - 1) in pages[-1].text


def test_empty_docx_returns_single_blank_page(tmp_path: Path) -> None:
    doc = Document()
    path = tmp_path / "empty.docx"
    doc.save(str(path))
    pages = extract_text(path)
    assert len(pages) == 1
    assert pages[0].text == ""
