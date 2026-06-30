"""Analytics service — fetches aggregated stats from Supabase RPCs."""

from __future__ import annotations

import logging
from typing import Any

from app.core.supabase import get_supabase_admin

logger = logging.getLogger(__name__)


async def get_aggregate_stats(user_id: str) -> dict[str, Any]:
    """Return total_queries, avg_latency_ms, queries_this_week."""
    sb = get_supabase_admin()
    try:
        resp = sb.rpc(
            "query_aggregate_stats",
            {"p_user_id": user_id},
        ).execute()
        if resp.data:
            row = resp.data[0]
            return {
                "total_queries": int(row.get("total_queries", 0)),
                "avg_latency_ms": int(row.get("avg_latency_ms", 0)),
                "queries_this_week": int(row.get("queries_this_week", 0)),
            }
    except Exception as exc:
        logger.warning("Failed to fetch aggregate stats: %s", exc)
    return {"total_queries": 0, "avg_latency_ms": 0, "queries_this_week": 0}


async def get_daily_query_counts(user_id: str, days: int = 14) -> list[dict]:
    """Return [{day: "2026-02-15", queryCount: 5}, ...] for the last N days."""
    sb = get_supabase_admin()
    try:
        resp = sb.rpc(
            "daily_query_counts",
            {"p_user_id": user_id, "p_days": days},
        ).execute()
        return [
            {"day": row["day"], "queryCount": int(row["query_count"])}
            for row in (resp.data or [])
        ]
    except Exception as exc:
        logger.warning("Failed to fetch daily query counts: %s", exc)
        return []


async def get_mode_distribution(user_id: str) -> list[dict]:
    """Return [{mode: "normal", count: 12}, ...] sorted desc by count."""
    sb = get_supabase_admin()
    try:
        resp = sb.rpc(
            "mode_distribution",
            {"p_user_id": user_id},
        ).execute()
        return [
            {"mode": row["mode"], "count": int(row["query_count"])}
            for row in (resp.data or [])
        ]
    except Exception as exc:
        logger.warning("Failed to fetch mode distribution: %s", exc)
        return []


async def get_top_subjects(user_id: str, limit: int = 5) -> list[dict]:
    """Return [{subjectName: "DBMS", queryCount: 8}, ...] top N subjects."""
    sb = get_supabase_admin()
    try:
        resp = sb.rpc(
            "top_subjects_by_queries",
            {"p_user_id": user_id, "p_limit": limit},
        ).execute()
        return [
            {
                "subjectId": row["subject_id"],
                "subjectName": row["subject_name"],
                "queryCount": int(row["query_count"]),
            }
            for row in (resp.data or [])
        ]
    except Exception as exc:
        logger.warning("Failed to fetch top subjects: %s", exc)
        return []
