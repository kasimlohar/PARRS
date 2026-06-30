"""Pydantic models for chat / RAG query endpoints."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

# Supported answer modes
AnswerMode = Literal["normal", "2-mark", "5-mark", "long-answer", "mcq", "summary"]


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"] = Field(
        ..., description="Message role — must be 'user' or 'assistant'",
    )
    content: str = Field(
        ..., min_length=1, max_length=5000,
        description="Message content (max 5000 chars per turn)",
    )


class RAGQueryRequest(BaseModel):
    """POST /api/rag-query body — matches frontend `ChatWindow` payload."""
    query: str = Field(
        ..., min_length=1, max_length=2000,
        description="User query (1-2000 chars)",
    )
    mode: AnswerMode = Field(
        default="normal",
        description="One of: normal, 2-mark, 5-mark, long-answer, mcq, summary",
    )
    subject_id: Optional[str] = Field(
        default=None,
        description="UUID of subject to scope retrieval",
        pattern=r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$",
    )
    conversation_history: list[ConversationMessage] = Field(
        default_factory=list,
        alias="conversationHistory",
        max_length=20,
        description="Prior conversation turns (max 20)",
    )

    model_config = {"populate_by_name": True}


class Citation(BaseModel):
    """Single citation reference — matches frontend `Citation` type."""
    document_name: str = Field(alias="documentName")
    page_number: Optional[int] = Field(default=None, alias="pageNumber")
    similarity_score: float = Field(alias="similarityScore")
    chunk_preview: str = Field(alias="chunkPreview")

    model_config = {"populate_by_name": True}


class RAGQueryResponse(BaseModel):
    """JSON (non-streaming) response for a RAG query."""
    answer: str
    citations: list[Citation] = []
    mode: str
    model_used: str = Field(alias="modelUsed", default="")
    latency_ms: int = Field(alias="latencyMs", default=0)

    model_config = {"populate_by_name": True}
