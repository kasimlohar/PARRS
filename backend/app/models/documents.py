"""Pydantic models for document endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    """Matches frontend `Document` type."""
    id: UUID
    subject_id: UUID = Field(alias="subjectId")
    name: str
    file_path: str = Field(alias="filePath")
    size_bytes: int = Field(alias="sizeBytes")
    page_count: Optional[int] = Field(default=None, alias="pageCount")
    chunks_indexed: int = Field(default=0, alias="chunksIndexed")
    status: str  # "processing" | "indexed" | "failed"
    error_message: Optional[str] = Field(default=None, alias="errorMessage")
    uploaded_at: datetime = Field(alias="uploadedAt")

    model_config = {"populate_by_name": True, "from_attributes": True}
