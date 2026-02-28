"""Pydantic models for chat / RAG query endpoints."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

# Supported answer modes
AnswerMode = Literal["normal", "2-mark", "5-mark", "long-answer", "mcq", "summary"]


class ConversationMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class RAGQueryRequest(BaseModel):
    """POST /api/rag-query body — matches frontend `ChatWindow` payload."""
    query: str = Field(..., min_length=1, max_length=2000)
    mode: AnswerMode = Field(
        default="normal",
        description="One of: normal, 2-mark, 5-mark, long-answer, mcq, summary",
    )
    subject_id: Optional[str] = Field(default=None, description="Filter retrieval to subject")
    conversation_history: list[ConversationMessage] = Field(
        default_factory=list,
        alias="conversationHistory",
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
