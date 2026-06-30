"""RAG query / chat endpoint — POST /api/rag-query (SSE streaming + JSON fallback)."""

from __future__ import annotations

import json
import logging
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.config import settings
from app.core.exceptions import LLMError, RetrievalError
from app.core.security import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.chat import RAGQueryRequest, RAGQueryResponse
from app.models.common import ApiResponse
from app.services.generation import generate_answer, stream_answer
from app.services.retrieval import hybrid_search

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Chat"])


def _log_query(
    user_id: str,
    subject_id: str | None,
    query_text: str,
    mode: str,
    chunks: list,
    latency_ms: int,
) -> str | None:
    """Best-effort insert into query_logs. Returns the log row id or None."""
    try:
        sb = get_supabase_admin()
        resp = sb.table("query_logs").insert({
            "user_id": user_id,
            "subject_id": subject_id,
            "query_text": query_text,
            "mode": mode,
            "retrieved_chunk_ids": [c.id for c in chunks],
            "chunk_count": len(chunks),
            "latency_ms": latency_ms,
            "provider": settings.default_llm_provider,
            "model_used": settings.default_llm_model,
        }).execute()
        if resp.data:
            return resp.data[0]["id"]
    except Exception as exc:
        logger.warning("Failed to log query: %s", exc)
    return None


def _log_generated_output(
    query_log_id: str,
    user_id: str,
    content: str,
    citations: list[dict],
    model_used: str,
) -> None:
    """Best-effort insert into generated_outputs."""
    try:
        sb = get_supabase_admin()
        sb.table("generated_outputs").insert({
            "query_log_id": query_log_id,
            "user_id": user_id,
            "content": content[:10000],  # cap to prevent huge rows
            "citations": citations,
            "model_used": model_used,
            "tokens_used": len(content.split()),  # rough estimate
            "grounded": len(citations) > 0,
        }).execute()
    except Exception as exc:
        logger.warning("Failed to log generated output: %s", exc)


@router.post("/rag-query")
async def rag_query(
    body: RAGQueryRequest,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    """
    Primary RAG endpoint.

    - If the client sends `Accept: text/event-stream`, responds with SSE streaming.
    - Otherwise returns a full JSON response.
    """
    start = time.perf_counter()

    # ── 0. Validate subject ownership (if subject_id provided) ────────────
    if body.subject_id:
        sb = get_supabase_admin()
        subj_resp = (
            sb.table("subjects")
            .select("id")
            .eq("id", body.subject_id)
            .eq("user_id", user.id)
            .execute()
        )
        if not subj_resp.data:
            raise HTTPException(status_code=404, detail="Subject not found")

    # ── 1. Retrieve relevant chunks ───────────────────────────────────────
    try:
        chunks = await hybrid_search(
            query=body.query,
            user_id=user.id,
            subject_id=body.subject_id,
        )
    except RetrievalError:
        raise
    except Exception as exc:
        logger.error("Retrieval failed: %s", exc, exc_info=True)
        raise RetrievalError(f"Search failed: {exc}") from exc

    retrieval_ms = int((time.perf_counter() - start) * 1000)
    logger.info(
        "RAG query [user=%s, subject=%s, mode=%s]: %d chunks retrieved in %dms",
        user.id, body.subject_id, body.mode,
        len(chunks), retrieval_ms,
    )

    # ── 2. Log the query (best-effort) ────────────────────────────────────
    query_log_id = _log_query(
        user_id=user.id,
        subject_id=body.subject_id,
        query_text=body.query,
        mode=body.mode,
        chunks=chunks,
        latency_ms=retrieval_ms,
    )

    # ── 3. Check if client wants SSE ──────────────────────────────────────
    accept = request.headers.get("accept", "")
    wants_stream = "text/event-stream" in accept

    if wants_stream:
        return StreamingResponse(
            stream_answer(
                query=body.query,
                mode=body.mode,
                chunks=chunks,
                conversation_history=body.conversation_history,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # ── 4. Non-streaming JSON response ────────────────────────────────────
    try:
        response = await generate_answer(
            query=body.query,
            mode=body.mode,
            chunks=chunks,
            conversation_history=body.conversation_history,
        )
    except LLMError:
        raise
    except Exception as exc:
        logger.error("Generation failed: %s", exc, exc_info=True)
        raise LLMError(f"Generation failed: {exc}") from exc

    # ── 5. Log the generated output (best-effort) ─────────────────────────
    if query_log_id:
        _log_generated_output(
            query_log_id=query_log_id,
            user_id=user.id,
            content=response.answer,
            citations=[c.model_dump(by_alias=True) for c in response.citations],
            model_used=response.model_used,
        )

    return ApiResponse(success=True, data=response)
