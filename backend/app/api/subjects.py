"""Subject CRUD endpoints — /api/subjects."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.common import ApiResponse
from app.models.subjects import SubjectCreate, SubjectOut

router = APIRouter(prefix="/subjects", tags=["Subjects"])


@router.get("", response_model=ApiResponse[list[SubjectOut]])
async def list_subjects(user: AuthUser = Depends(get_current_user)):
    """List all subjects for the authenticated user, ordered by semester."""
    sb = get_supabase_admin()
    resp = (
        sb.table("subjects")
        .select("*")
        .eq("user_id", user.id)
        .order("semester")
        .order("name")
        .execute()
    )
    subjects = [SubjectOut(**row) for row in (resp.data or [])]
    return ApiResponse(success=True, data=subjects)


@router.post("", response_model=ApiResponse[SubjectOut], status_code=status.HTTP_201_CREATED)
async def create_subject(body: SubjectCreate, user: AuthUser = Depends(get_current_user)):
    """Create a new subject."""
    sb = get_supabase_admin()

    # Check for duplicate name within same user + semester
    existing = (
        sb.table("subjects")
        .select("id")
        .eq("user_id", user.id)
        .eq("name", body.name)
        .eq("semester", body.semester)
        .maybe_single()
        .execute()
    )
    if existing.data:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A subject with this name already exists in this semester",
        )

    resp = (
        sb.table("subjects")
        .insert({"user_id": user.id, "name": body.name, "semester": body.semester})
        .execute()
    )
    subject = SubjectOut(**resp.data[0])
    return ApiResponse(success=True, data=subject)


@router.delete("/{subject_id}", response_model=ApiResponse)
async def delete_subject(subject_id: str, user: AuthUser = Depends(get_current_user)):
    """Delete a subject and all associated documents/chunks (cascade)."""
    sb = get_supabase_admin()

    # Verify ownership
    existing = (
        sb.table("subjects")
        .select("id")
        .eq("id", subject_id)
        .eq("user_id", user.id)
        .maybe_single()
        .execute()
    )
    if not existing.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")

    sb.table("subjects").delete().eq("id", subject_id).eq("user_id", user.id).execute()

    return ApiResponse(success=True, message="Subject deleted")
