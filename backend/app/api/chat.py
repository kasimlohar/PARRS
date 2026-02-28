"""RAG query / chat endpoint — POST /api/rag-query (SSE streaming + JSON fallback)."""

from __future__ import annotations

import json
import logging
import time

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.core.security import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.chat import RAGQueryRequest, RAGQueryResponse
from app.models.common import ApiResponse
from app.services.generation import generate_answer, stream_answer
from app.services.retrieval import hybrid_search

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Chat"])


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

    # ── 1. Retrieve relevant chunks ───────────────────────────────────────
    chunks = await hybrid_search(
        query=body.query,
        user_id=user.id,
        subject_id=body.subject_id,
    )

    # ── 2. Log the query ──────────────────────────────────────────────────
    sb = get_supabase_admin()
    latency_ms = int((time.perf_counter() - start) * 1000)

    log_row = {
        "user_id": user.id,
        "subject_id": body.subject_id,
        "query_text": body.query,
        "mode": body.mode,
        "retrieved_chunk_ids": [c.id for c in chunks],
        "latency_ms": latency_ms,
    }
    try:
        sb.table("query_logs").insert(log_row).execute()
    except Exception as exc:
        logger.warning("Failed to log query: %s", exc)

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
    response = await generate_answer(
        query=body.query,
        mode=body.mode,
        chunks=chunks,
        conversation_history=body.conversation_history,
    )

    return ApiResponse(success=True, data=response)
