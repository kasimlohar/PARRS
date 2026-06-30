"""Subject CRUD endpoints — /api/subjects."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.common import ApiResponse
from app.models.subjects import SubjectCreate, SubjectOut, SubjectUpdate

router = APIRouter(prefix="/subjects", tags=["Subjects"])

_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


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


@router.put("/{subject_id}", response_model=ApiResponse[SubjectOut])
async def update_subject(
    subject_id: str,
    body: SubjectUpdate,
    user: AuthUser = Depends(get_current_user),
):
    """Update a subject's name and/or semester."""
    if not _UUID_RE.match(subject_id):
        raise HTTPException(status_code=400, detail="Invalid subject ID format")

    sb = get_supabase_admin()

    # Verify ownership
    existing = (
        sb.table("subjects")
        .select("id")
        .eq("id", subject_id)
        .eq("user_id", user.id)
        .execute()
    )
    if not existing.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")

    updates = body.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    # Check for duplicate name within same user + semester (if name or semester changes)
    if "name" in updates or "semester" in updates:
        check_name = updates.get("name")
        check_sem = updates.get("semester")
        # Need to fetch current values for fields not being changed
        if check_name is None or check_sem is None:
            current = sb.table("subjects").select("name, semester").eq("id", subject_id).execute()
            if current.data:
                check_name = check_name or current.data[0]["name"]
                check_sem = check_sem or current.data[0]["semester"]

        dup = (
            sb.table("subjects")
            .select("id")
            .eq("user_id", user.id)
            .eq("name", check_name)
            .eq("semester", check_sem)
            .neq("id", subject_id)
            .execute()
        )
        if dup.data:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A subject with this name already exists in this semester",
            )

    resp = (
        sb.table("subjects")
        .update(updates)
        .eq("id", subject_id)
        .eq("user_id", user.id)
        .execute()
    )
    subject = SubjectOut(**resp.data[0])
    return ApiResponse(success=True, data=subject)


@router.delete("/{subject_id}", response_model=ApiResponse)
async def delete_subject(subject_id: str, user: AuthUser = Depends(get_current_user)):
    """Delete a subject and all associated documents/chunks (cascade)."""
    if not _UUID_RE.match(subject_id):
        raise HTTPException(status_code=400, detail="Invalid subject ID format")

    sb = get_supabase_admin()

    # Verify ownership
    existing = (
        sb.table("subjects")
        .select("id")
        .eq("id", subject_id)
        .eq("user_id", user.id)
        .execute()
    )
    if not existing.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")

    sb.table("subjects").delete().eq("id", subject_id).eq("user_id", user.id).execute()

    return ApiResponse(success=True, message="Subject deleted")
