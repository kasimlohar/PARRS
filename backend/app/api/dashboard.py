"""Dashboard endpoint — GET /api/dashboard/stats."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.common import ApiResponse
from app.models.dashboard import (
    DashboardStats,
    DailyQueryCount,
    ModeCount,
    RecentQuery,
    SubjectQueryCount,
)
from app.services.analytics import (
    get_aggregate_stats,
    get_daily_query_counts,
    get_mode_distribution,
    get_top_subjects,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=ApiResponse[DashboardStats])
async def get_dashboard_stats(user: AuthUser = Depends(get_current_user)):
    """Return aggregated stats + analytics for the authenticated user."""
    sb = get_supabase_admin()
    uid = user.id

    # ── Core counts (subjects, documents, chunks) ─────────────────────────
    subjects_resp = sb.table("subjects").select("id", count="exact").eq("user_id", uid).execute()
    total_subjects = subjects_resp.count or 0

    docs_resp = sb.table("documents").select("id", count="exact").eq("user_id", uid).execute()
    total_documents = docs_resp.count or 0

    chunks_resp = sb.table("chunks").select("id", count="exact").eq("user_id", uid).execute()
    total_chunks = chunks_resp.count or 0

    # ── Recent queries (last 10) ──────────────────────────────────────────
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

    # ── Analytics (via RPCs — best-effort) ────────────────────────────────
    agg = await get_aggregate_stats(uid)
    daily_raw = await get_daily_query_counts(uid, days=14)
    mode_raw = await get_mode_distribution(uid)
    subjects_raw = await get_top_subjects(uid, limit=5)

    stats = DashboardStats(
        totalSubjects=total_subjects,
        totalDocuments=total_documents,
        totalChunksIndexed=total_chunks,
        totalQueries=agg["total_queries"],
        avgLatencyMs=agg["avg_latency_ms"],
        queriesThisWeek=agg["queries_this_week"],
        recentQueries=recent_queries,
        dailyQueryCounts=[DailyQueryCount(**d) for d in daily_raw],
        modeDistribution=[ModeCount(**m) for m in mode_raw],
        topSubjects=[SubjectQueryCount(**s) for s in subjects_raw],
    )

    return ApiResponse(success=True, data=stats)
