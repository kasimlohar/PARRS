"""Dashboard endpoint — GET /api/dashboard/stats."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.common import ApiResponse
from app.models.dashboard import DashboardStats, RecentQuery

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=ApiResponse[DashboardStats])
async def get_dashboard_stats(user: AuthUser = Depends(get_current_user)):
    """Return aggregated stats for the authenticated user."""
    sb = get_supabase_admin()
    uid = user.id

    # Total subjects
    subjects_resp = sb.table("subjects").select("id", count="exact").eq("user_id", uid).execute()
    total_subjects = subjects_resp.count or 0

    # Total documents
    docs_resp = sb.table("documents").select("id", count="exact").eq("user_id", uid).execute()
    total_documents = docs_resp.count or 0

    # Total chunks indexed
    chunks_resp = sb.table("chunks").select("id", count="exact").eq("user_id", uid).execute()
    total_chunks = chunks_resp.count or 0

    # Recent queries (last 10)
    queries_resp = (
        sb.table("query_logs")
        .select("id, query_text, mode, subject_id, created_at, subjects(name)")
        .eq("user_id", uid)
        .order("created_at", desc=True)
        .limit(10)
        .execute()
    )

    recent_queries = [
        RecentQuery(
            id=q["id"],
            query=q["query_text"],
            mode=q["mode"],
            subjectName=q.get("subjects", {}).get("name") if q.get("subjects") else None,
            createdAt=q["created_at"],
        )
        for q in (queries_resp.data or [])
    ]

    stats = DashboardStats(
        totalSubjects=total_subjects,
        totalDocuments=total_documents,
        totalChunksIndexed=total_chunks,
        recentQueries=recent_queries,
    )

    return ApiResponse(success=True, data=stats)
