"""Document ingestion pipeline.

upload → extract text → chunk → embed → store in Supabase.
"""

from __future__ import annotations

import logging

from app.config import settings
from app.core.supabase import get_supabase_admin
from app.core.exceptions import DocumentProcessingError, DuplicateDocumentError, FileTooLargeError
from app.services.cache import cache_invalidate_prefix
from app.services.embeddings import embed_texts
from app.utils.text_extraction import extract_text, is_supported_file, ALLOWED_EXTENSIONS
from app.utils.chunking import chunk_pages
from app.utils.hashing import sha256_hash

logger = logging.getLogger(__name__)


async def ingest_document(
    file_bytes: bytes,
    filename: str,
    subject_id: str,
    user_id: str,
) -> dict:
    """Full ingestion pipeline for an uploaded document.

    Returns the inserted document row as a dict.
    """
    # ── 1. Validate size ──────────────────────────────────────────────────
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise FileTooLargeError(settings.max_file_size_mb)

    # ── 1b. Validate file type ────────────────────────────────────────────
    if not is_supported_file(filename):
        allowed = ", ".join(f".{e}" for e in sorted(ALLOWED_EXTENSIONS))
        raise DocumentProcessingError(f"Unsupported file type. Allowed: {allowed}")

    # ── 2. Dedup by hash ──────────────────────────────────────────────────
    file_hash = sha256_hash(file_bytes)
    sb = get_supabase_admin()

    existing = (
        sb.table("documents")
        .select("id")
        .eq("user_id", user_id)
        .eq("file_hash", file_hash)
        .execute()
    )
    if existing.data:
        raise DuplicateDocumentError()

    # ── 3. Check document limit per subject ───────────────────────────────
    count_resp = (
        sb.table("documents")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .eq("subject_id", subject_id)
        .execute()
    )
    if count_resp.count and count_resp.count >= settings.max_documents_per_subject:
        raise DocumentProcessingError(
            f"Maximum of {settings.max_documents_per_subject} documents per subject reached"
        )

    # ── 4. Upload to Supabase Storage ─────────────────────────────────────
    storage_path = f"{user_id}/{subject_id}/{file_hash}_{filename}"
    try:
        sb.storage.from_("documents").upload(storage_path, file_bytes, {"x-upsert": "true"})
    except Exception as exc:
        logger.error("Storage upload failed: %s", exc)
        raise DocumentProcessingError(f"Storage upload failed: {exc}")

    # ── 5. Extract text ───────────────────────────────────────────────────
    try:
        pages = extract_text(file_bytes, filename)
    except Exception as exc:
        logger.error("Text extraction failed for %s: %s", filename, exc)
        _cleanup_storage(sb, storage_path)
        # Still create the doc row but mark as failed
        doc = _insert_document(sb, user_id, subject_id, filename, storage_path, file_hash, len(file_bytes), None, "failed", str(exc))
        return doc

    page_count = len(pages)

    # ── 6. Chunk ──────────────────────────────────────────────────────────
    page_tuples = [(p.page_number, p.text) for p in pages]
    chunks = chunk_pages(page_tuples)

    if not chunks:
        _cleanup_storage(sb, storage_path)
        doc = _insert_document(sb, user_id, subject_id, filename, storage_path, file_hash, len(file_bytes), page_count, "failed", "No extractable text found")
        return doc

    # ── 7. Embed ──────────────────────────────────────────────────────────
    try:
        embeddings = await embed_texts([c.text for c in chunks])
    except Exception as exc:
        logger.error("Embedding failed for %s: %s", filename, exc)
        _cleanup_storage(sb, storage_path)
        doc = _insert_document(sb, user_id, subject_id, filename, storage_path, file_hash, len(file_bytes), page_count, "failed", str(exc))
        return doc

    # ── 8. Insert document row ────────────────────────────────────────────
    doc = _insert_document(
        sb, user_id, subject_id, filename, storage_path, file_hash,
        len(file_bytes), page_count, "indexed", None, len(chunks),
    )
    doc_id = doc["id"]

    # ── 9. Insert chunks ──────────────────────────────────────────────────
    chunk_rows = [
        {
            "document_id": doc_id,
            "user_id": user_id,
            "subject_id": subject_id,
            "content": c.text,
            "embedding": emb,
            "chunk_index": c.chunk_index,
            "page_number": c.page_number,
            "token_count": c.token_count,
            "metadata": {"filename": filename},
        }
        for c, emb in zip(chunks, embeddings)
    ]

    # Insert in batches of 100
    batch_size = 100
    for i in range(0, len(chunk_rows), batch_size):
        batch = chunk_rows[i : i + batch_size]
        sb.table("chunks").insert(batch).execute()

    logger.info("Ingested %s: %d pages, %d chunks", filename, page_count, len(chunks))

    # Invalidate retrieval & generation cache for this user (new chunks available)
    await cache_invalidate_prefix(f"ret:{user_id[:8]}:")
    await cache_invalidate_prefix(f"gen:")

    return doc


def _cleanup_storage(sb, storage_path: str) -> None:
    """Best-effort removal of an uploaded file from Supabase Storage."""
    try:
        sb.storage.from_("documents").remove([storage_path])
    except Exception as exc:
        logger.warning("Storage cleanup failed for %s: %s", storage_path, exc)


def _insert_document(
    sb,
    user_id: str,
    subject_id: str,
    name: str,
    file_path: str,
    file_hash: str,
    size_bytes: int,
    page_count: int | None,
    status: str,
    error_message: str | None = None,
    chunks_indexed: int = 0,
) -> dict:
    row = {
        "user_id": user_id,
        "subject_id": subject_id,
        "name": name,
        "file_path": file_path,
        "file_hash": file_hash,
        "size_bytes": size_bytes,
        "page_count": page_count,
        "chunks_indexed": chunks_indexed,
        "status": status,
        "error_message": error_message,
    }
    resp = sb.table("documents").insert(row).execute()
    return resp.data[0]
