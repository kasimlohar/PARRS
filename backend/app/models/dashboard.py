"""Pydantic models for dashboard endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class RecentQuery(BaseModel):
    """Matches frontend `RecentQuery` type."""
    id: UUID
    query: str
    mode: str
    subject_name: Optional[str] = Field(default=None, alias="subjectName")
    created_at: datetime = Field(alias="createdAt")

    model_config = {"populate_by_name": True}


class DailyQueryCount(BaseModel):
    """Single day in the activity chart."""
    day: str
    query_count: int = Field(alias="queryCount")

    model_config = {"populate_by_name": True}


class ModeCount(BaseModel):
    """Single mode in the distribution breakdown."""
    mode: str
    count: int

    model_config = {"populate_by_name": True}


class SubjectQueryCount(BaseModel):
    """Subject ranked by query activity."""
    subject_id: Optional[str] = Field(default=None, alias="subjectId")
    subject_name: str = Field(alias="subjectName")
    query_count: int = Field(alias="queryCount")

    model_config = {"populate_by_name": True}


class DashboardStats(BaseModel):
    """Matches frontend `DashboardStats` type — now with rich analytics."""
    total_subjects: int = Field(default=0, alias="totalSubjects")
    total_documents: int = Field(default=0, alias="totalDocuments")
    total_chunks_indexed: int = Field(default=0, alias="totalChunksIndexed")
    total_queries: int = Field(default=0, alias="totalQueries")
    avg_latency_ms: int = Field(default=0, alias="avgLatencyMs")
    queries_this_week: int = Field(default=0, alias="queriesThisWeek")
    recent_queries: list[RecentQuery] = Field(default_factory=list, alias="recentQueries")
    daily_query_counts: list[DailyQueryCount] = Field(default_factory=list, alias="dailyQueryCounts")
    mode_distribution: list[ModeCount] = Field(default_factory=list, alias="modeDistribution")
    top_subjects: list[SubjectQueryCount] = Field(default_factory=list, alias="topSubjects")

    model_config = {"populate_by_name": True}

