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


class DashboardStats(BaseModel):
    """Matches frontend `DashboardStats` type."""
    total_subjects: int = Field(default=0, alias="totalSubjects")
    total_documents: int = Field(default=0, alias="totalDocuments")
    total_chunks_indexed: int = Field(default=0, alias="totalChunksIndexed")
    recent_queries: list[RecentQuery] = Field(default_factory=list, alias="recentQueries")

    model_config = {"populate_by_name": True}
