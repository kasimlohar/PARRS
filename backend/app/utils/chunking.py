"""Recursive token-based text chunking with overlap."""

from __future__ import annotations

from dataclasses import dataclass

import tiktoken

from app.config import settings


@dataclass
class Chunk:
    text: str
    chunk_index: int
    page_number: int | None
    token_count: int


# Sentence-level splitters (ordered by priority)
_SEPARATORS = ["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " "]

_enc = tiktoken.encoding_for_model("gpt-4o")  # cl100k_base — same used by text-embedding-3-small


def _count_tokens(text: str) -> int:
    return len(_enc.encode(text))


def _split_text(text: str, sep: str) -> list[str]:
    """Split text by separator, keeping the separator at the end of each piece."""
    parts = text.split(sep)
    result: list[str] = []
    for i, part in enumerate(parts):
        if i < len(parts) - 1:
            result.append(part + sep)
        else:
            result.append(part)
    return [p for p in result if p.strip()]


def _recursive_split(text: str, max_tokens: int, separators: list[str]) -> list[str]:
    """Recursively split text to fit within max_tokens."""
    if _count_tokens(text) <= max_tokens:
        return [text]

    if not separators:
        # Fallback: hard-split by tokens
        tokens = _enc.encode(text)
        chunks: list[str] = []
        for i in range(0, len(tokens), max_tokens):
            chunks.append(_enc.decode(tokens[i : i + max_tokens]))
        return chunks

    sep = separators[0]
    pieces = _split_text(text, sep)

    if len(pieces) <= 1:
        return _recursive_split(text, max_tokens, separators[1:])

    result: list[str] = []
    for piece in pieces:
        result.extend(_recursive_split(piece, max_tokens, separators[1:]))
    return result


def chunk_pages(
    pages: list[tuple[int, str]],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[Chunk]:
    """Chunk extracted pages into overlapping token windows.

    Args:
        pages: List of (page_number, text) tuples.
        chunk_size: Max tokens per chunk (default from settings).
        chunk_overlap: Token overlap between consecutive chunks (default from settings).

    Returns:
        List of Chunk objects with global chunk_index.
    """
    _size = chunk_size or settings.chunk_size
    _overlap = chunk_overlap or settings.chunk_overlap

    # First split each page into segments ≤ chunk_size
    raw_segments: list[tuple[int | None, str]] = []  # (page_number, text)
    for page_num, text in pages:
        segments = _recursive_split(text.strip(), _size, list(_SEPARATORS))
        for seg in segments:
            raw_segments.append((page_num, seg.strip()))

    # Merge small consecutive segments from the same page
    chunks: list[Chunk] = []
    buffer = ""
    buffer_page: int | None = None
    idx = 0

    for page_num, seg in raw_segments:
        candidate = (buffer + " " + seg).strip() if buffer else seg
        if _count_tokens(candidate) <= _size:
            buffer = candidate
            buffer_page = buffer_page or page_num
        else:
            if buffer:
                tc = _count_tokens(buffer)
                chunks.append(Chunk(text=buffer, chunk_index=idx, page_number=buffer_page, token_count=tc))
                idx += 1
                # Keep overlap from the end of the buffer
                if _overlap > 0:
                    tokens = _enc.encode(buffer)
                    overlap_text = _enc.decode(tokens[-_overlap:]) if len(tokens) > _overlap else buffer
                    candidate_with_overlap = (overlap_text + " " + seg).strip()
                    # If overlap+segment still exceeds chunk_size, drop overlap
                    if _count_tokens(candidate_with_overlap) > _size:
                        buffer = seg
                    else:
                        buffer = candidate_with_overlap
                else:
                    buffer = seg
                buffer_page = page_num
            else:
                buffer = seg
                buffer_page = page_num

    # Flush remaining buffer
    if buffer.strip():
        tc = _count_tokens(buffer)
        chunks.append(Chunk(text=buffer, chunk_index=idx, page_number=buffer_page, token_count=tc))

    return chunks
