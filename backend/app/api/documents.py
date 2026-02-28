"""Document endpoints — upload, list, delete."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.core.security import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.common import ApiResponse
from app.models.documents import DocumentOut
from app.services.ingestion import ingest_document

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=ApiResponse[list[DocumentOut]])
async def list_documents(
    subjectId: str | None = None,
    user: AuthUser = Depends(get_current_user),
):
    """List documents, optionally filtered by subject."""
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
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    file_bytes = await file.read()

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
    sb = get_supabase_admin()

    existing = (
        sb.table("documents")
        .select("id, file_path")
        .eq("id", document_id)
        .eq("user_id", user.id)
        .maybe_single()
        .execute()
    )
    if not existing.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Delete from storage
    file_path = existing.data.get("file_path", "")
    if file_path:
        try:
            sb.storage.from_("documents").remove([file_path])
        except Exception as exc:
            logger.warning("Storage delete failed for %s: %s", file_path, exc)

    # Delete DB row (chunks cascade)
    sb.table("documents").delete().eq("id", document_id).eq("user_id", user.id).execute()

    return ApiResponse(success=True, message="Document deleted")
