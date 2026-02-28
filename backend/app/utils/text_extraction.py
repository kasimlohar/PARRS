"""Extract plain text from uploaded documents (PDF, PPTX, DOCX, TXT)."""

from __future__ import annotations

import io
from typing import NamedTuple

import pdfplumber
from pptx import Presentation
from docx import Document as DocxDocument


class ExtractedPage(NamedTuple):
    page_number: int
    text: str


def extract_text(file_bytes: bytes, filename: str) -> list[ExtractedPage]:
    """Return a list of (page_number, text) tuples from the uploaded file.

    Supported formats: .pdf, .pptx, .docx, .txt / .md
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext == "pdf":
        return _extract_pdf(file_bytes)
    elif ext == "pptx":
        return _extract_pptx(file_bytes)
    elif ext == "docx":
        return _extract_docx(file_bytes)
    elif ext in ("txt", "md"):
        return _extract_txt(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: .{ext}")


def _extract_pdf(data: bytes) -> list[ExtractedPage]:
    pages: list[ExtractedPage] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append(ExtractedPage(page_number=i, text=text))
    return pages


def _extract_pptx(data: bytes) -> list[ExtractedPage]:
    prs = Presentation(io.BytesIO(data))
    pages: list[ExtractedPage] = []
    for i, slide in enumerate(prs.slides, start=1):
        parts: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                parts.append(shape.text_frame.text)
        text = "\n".join(parts)
        if text.strip():
            pages.append(ExtractedPage(page_number=i, text=text))
    return pages


def _extract_docx(data: bytes) -> list[ExtractedPage]:
    doc = DocxDocument(io.BytesIO(data))
    full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if not full_text.strip():
        return []
    # DOCX has no native pages — treat the whole document as page 1
    return [ExtractedPage(page_number=1, text=full_text)]


def _extract_txt(data: bytes) -> list[ExtractedPage]:
    text = data.decode("utf-8", errors="replace")
    if not text.strip():
        return []
    return [ExtractedPage(page_number=1, text=text)]
