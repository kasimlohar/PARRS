"""Extract plain text from uploaded documents (PDF, PPTX, DOCX, TXT).

Extracts body text AND tables from each format so tabular data isn't silently
dropped during ingestion.
"""

from __future__ import annotations

import io
import logging
from typing import NamedTuple

import pdfplumber
from pptx import Presentation
from docx import Document as DocxDocument

logger = logging.getLogger(__name__)

# Supported file extensions (lowercase, without dot)
ALLOWED_EXTENSIONS: frozenset[str] = frozenset({"pdf", "pptx", "docx", "txt", "md"})


class ExtractedPage(NamedTuple):
    page_number: int
    text: str


def is_supported_file(filename: str) -> bool:
    """Return True if the filename has a supported extension."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in ALLOWED_EXTENSIONS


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


# ── PDF ───────────────────────────────────────────────────────────────────────

def _extract_pdf(data: bytes) -> list[ExtractedPage]:
    pages: list[ExtractedPage] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            parts: list[str] = []

            # Body text
            text = page.extract_text() or ""
            if text.strip():
                parts.append(text)

            # Tables – render each as pipe-separated rows
            try:
                for table in page.extract_tables():
                    if not table:
                        continue
                    rows: list[str] = []
                    for row in table:
                        cells = [str(c).strip() if c else "" for c in row]
                        rows.append(" | ".join(cells))
                    parts.append("\n".join(rows))
            except Exception:
                logger.debug("Table extraction failed on page %d, skipping tables", i)

            combined = "\n\n".join(parts)
            if combined.strip():
                pages.append(ExtractedPage(page_number=i, text=combined))
    return pages


# ── PPTX ──────────────────────────────────────────────────────────────────────

def _extract_pptx(data: bytes) -> list[ExtractedPage]:
    prs = Presentation(io.BytesIO(data))
    pages: list[ExtractedPage] = []
    for i, slide in enumerate(prs.slides, start=1):
        parts: list[str] = []
        for shape in slide.shapes:
            # Text frames (titles, body, captions)
            if shape.has_text_frame:
                frame_text = shape.text_frame.text.strip()
                if frame_text:
                    parts.append(frame_text)
            # Tables
            if shape.has_table:
                for row in shape.table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    parts.append(" | ".join(cells))
        # Speaker notes
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                parts.append(f"[Speaker Notes] {notes}")

        text = "\n".join(parts)
        if text.strip():
            pages.append(ExtractedPage(page_number=i, text=text))
    return pages


# ── DOCX ──────────────────────────────────────────────────────────────────────

def _extract_docx(data: bytes) -> list[ExtractedPage]:
    doc = DocxDocument(io.BytesIO(data))
    parts: list[str] = []

    # Paragraphs
    for p in doc.paragraphs:
        if p.text.strip():
            parts.append(p.text)

    # Tables
    for table in doc.tables:
        rows: list[str] = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append(" | ".join(cells))
        if rows:
            parts.append("\n".join(rows))

    full_text = "\n".join(parts)
    if not full_text.strip():
        return []
    # DOCX has no native pages — treat the whole document as page 1
    return [ExtractedPage(page_number=1, text=full_text)]


# ── Plain text / Markdown ─────────────────────────────────────────────────────

def _extract_txt(data: bytes) -> list[ExtractedPage]:
    text = data.decode("utf-8", errors="replace")
    if not text.strip():
        return []
    return [ExtractedPage(page_number=1, text=text)]
