"""Pydantic models for subject endpoints."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SubjectCreate(BaseModel):
    """POST /api/subjects body."""
    name: str = Field(..., min_length=1, max_length=255)
    semester: int = Field(..., ge=1, le=8)


class SubjectUpdate(BaseModel):
    """PUT /api/subjects/{id} body — all fields optional."""
    name: str | None = Field(default=None, min_length=1, max_length=255)
    semester: int | None = Field(default=None, ge=1, le=8)


class SubjectOut(BaseModel):
    """Response model — matches frontend `Subject` type."""
    id: UUID
    name: str
    semester: int
    document_count: int = Field(default=0, alias="documentCount")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = {"populate_by_name": True, "from_attributes": True}
