"""Unified document text extractor for PDF and DOCX inputs."""

from __future__ import annotations

from pathlib import Path

import pdfplumber
from docx import Document
from pydantic import BaseModel, ConfigDict, Field

PARAGRAPHS_PER_PAGE = 40
"""DOCX has no native page concept. We synthesise pages by bucketing paragraphs."""

SUPPORTED_SUFFIXES = {".pdf", ".docx"}


class Page(BaseModel):
    """One page of extracted text, 1-indexed."""

    model_config = ConfigDict(extra="forbid")

    number: int = Field(ge=1)
    text: str


def extract_text(path: Path | str) -> list[Page]:
    """Extract pages of text from a PDF or DOCX file.

    Dispatches on the file suffix. Returns an empty-text Page for blank pages
    rather than dropping them so downstream section detection can still anchor
    against page numbers. Raises FileNotFoundError and ValueError on input
    problems — never returns silently on a missing file.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Protocol file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(path)
    if suffix == ".docx":
        return _extract_docx(path)
    raise ValueError(
        f"Unsupported extension {suffix!r}; supported formats are {sorted(SUPPORTED_SUFFIXES)}"
    )


def _extract_pdf(path: Path) -> list[Page]:
    pages: list[Page] = []
    with pdfplumber.open(path) as pdf:
        for idx, pdf_page in enumerate(pdf.pages, start=1):
            raw = pdf_page.extract_text() or ""
            pages.append(Page(number=idx, text=_clean(raw)))
    return pages


def _extract_docx(path: Path) -> list[Page]:
    doc = Document(str(path))
    paragraphs = [p.text for p in doc.paragraphs]
    pages: list[Page] = []
    if not paragraphs:
        return [Page(number=1, text="")]
    for start in range(0, len(paragraphs), PARAGRAPHS_PER_PAGE):
        chunk = paragraphs[start : start + PARAGRAPHS_PER_PAGE]
        page_no = (start // PARAGRAPHS_PER_PAGE) + 1
        text = _clean("\n".join(chunk))
        pages.append(Page(number=page_no, text=text))
    return pages


def _clean(text: str) -> str:
    # Strip null bytes and normalise surrounding whitespace.
    return text.replace("\x00", "").strip()
