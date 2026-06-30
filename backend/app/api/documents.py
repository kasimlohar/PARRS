"""Document endpoints — upload, list, delete with hardened validation."""

from __future__ import annotations

import logging
import re

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.core.security import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.common import ApiResponse
from app.models.documents import DocumentOut
from app.services.ingestion import ingest_document
from app.utils.text_extraction import ALLOWED_EXTENSIONS

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])

# UUID v4 pattern for path parameter validation
_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

# Magic bytes for supported binary formats
_MAGIC_BYTES: dict[str, list[bytes]] = {
    "pdf":  [b"%PDF"],
    "pptx": [b"PK\x03\x04", b"PK\x05\x06"],  # ZIP-based (Office Open XML)
    "docx": [b"PK\x03\x04", b"PK\x05\x06"],  # ZIP-based (Office Open XML)
}

# Maximum filename length
_MAX_FILENAME_LEN = 255


@router.get("", response_model=ApiResponse[list[DocumentOut]])
async def list_documents(
    subjectId: str | None = None,
    user: AuthUser = Depends(get_current_user),
):
    """List documents, optionally filtered by subject."""
    # Validate subjectId format if provided
    if subjectId and not _UUID_RE.match(subjectId):
        raise HTTPException(status_code=400, detail="Invalid subject ID format")

    sb = get_supabase_admin()
    query = sb.table("documents").select("*").eq("user_id", user.id)
    if subjectId:
        query = query.eq("subject_id", subjectId)
    query = query.order("uploaded_at", desc=True)
    resp = query.execute()

    documents = [DocumentOut(**row) for row in (resp.data or [])]
    return ApiResponse(success=True, data=documents)


@router.post("/upload", response_model=ApiResponse[DocumentOut], status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    subjectId: str = Form(...),
    user: AuthUser = Depends(get_current_user),
):
    """Upload a document — triggers the full ingestion pipeline."""
    # ── Validate subjectId format ─────────────────────────────────────────
    if not _UUID_RE.match(subjectId):
        raise HTTPException(status_code=400, detail="Invalid subject ID format")

    # ── Validate filename ─────────────────────────────────────────────────
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    if len(file.filename) > _MAX_FILENAME_LEN:
        raise HTTPException(status_code=400, detail=f"Filename too long (max {_MAX_FILENAME_LEN} chars)")

    # Reject filenames with path traversal attempts
    if ".." in file.filename or "/" in file.filename or "\\" in file.filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    # ── Validate extension ────────────────────────────────────────────────
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(f".{e}" for e in sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {allowed}")

    # ── Read and validate file content ────────────────────────────────────
    file_bytes = await file.read()

    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    # Magic-byte validation for binary formats
    expected_magic = _MAGIC_BYTES.get(ext)
    if expected_magic:
        if not any(file_bytes[:len(m)] == m for m in expected_magic):
            raise HTTPException(
                status_code=400,
                detail=f"File content does not match .{ext} format — possible wrong extension or corrupted file",
            )

    doc_dict = await ingest_document(
        file_bytes=file_bytes,
        filename=file.filename,
        subject_id=subjectId,
        user_id=user.id,
    )

    document = DocumentOut(**doc_dict)
    return ApiResponse(success=True, data=document, message="Document uploaded and indexed")


@router.delete("/{document_id}", response_model=ApiResponse)
async def delete_document(document_id: str, user: AuthUser = Depends(get_current_user)):
    """Delete a document and its chunks (cascade)."""
    if not _UUID_RE.match(document_id):
        raise HTTPException(status_code=400, detail="Invalid document ID format")

    sb = get_supabase_admin()

    existing = (
        sb.table("documents")
        .select("id, file_path")
        .eq("id", document_id)
        .eq("user_id", user.id)
        .execute()
    )
    if not existing.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Delete from storage
    file_path = existing.data[0].get("file_path", "")
    if file_path:
        try:
            sb.storage.from_("documents").remove([file_path])
        except Exception as exc:
            logger.warning("Storage delete failed for %s: %s", file_path, exc)

    # Delete DB row (chunks cascade)
    sb.table("documents").delete().eq("id", document_id).eq("user_id", user.id).execute()

    return ApiResponse(success=True, message="Document deleted")
