"""Retrieval service — hybrid vector + BM25 search with Reciprocal Rank Fusion."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from app.config import settings
from app.core.exceptions import RetrievalError
from app.core.supabase import get_supabase_admin
from app.services.embeddings import embed_query

logger = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    id: str
    document_id: str
    subject_id: str
    content: str
    chunk_index: int
    page_number: int | None
    metadata: dict
    score: float            # final RRF/hybrid score
    document_name: str = ""  # populated after join


async def hybrid_search(
    query: str,
    user_id: str,
    subject_id: Optional[str] = None,
    top_k: Optional[int] = None,
    rerank_n: Optional[int] = None,
) -> list[RetrievedChunk]:
    """Run hybrid vector + BM25 search, fuse with RRF, and return top chunks.

    Args:
        query:      User query string.
        user_id:    Authenticated user's UUID.
        subject_id: Optionally scope search to a single subject.
        top_k:      Number of candidates from each retrieval method (default from settings).
        rerank_n:   Final number of chunks to return after RRF (default from settings).

    Returns:
        Sorted list of RetrievedChunk (highest score first).
    """
    _top_k = top_k or settings.retrieval_top_k
    _rerank_n = rerank_n or settings.rerank_top_n

    try:
        sb = get_supabase_admin()

        # ── 1. Vector search ──────────────────────────────────────────────
        query_embedding = await embed_query(query)

        vector_resp = sb.rpc(
            "match_chunks",
            {
                "query_embedding": query_embedding,
                "filter_user_id": user_id,
                "filter_subject_id": subject_id,
                "match_count": _top_k,
                "match_threshold": settings.similarity_threshold,
            },
        ).execute()

        vector_results: list[dict] = vector_resp.data or []
        logger.info("Vector search returned %d results", len(vector_results))

        # ── 2. BM25 search ───────────────────────────────────────────────
        bm25_resp = sb.rpc(
            "bm25_search",
            {
                "query_text": query,
                "filter_user_id": user_id,
                "filter_subject_id": subject_id,
                "match_count": _top_k,
            },
        ).execute()

        bm25_results: list[dict] = bm25_resp.data or []
        logger.info("BM25 search returned %d results", len(bm25_results))

    except RetrievalError:
        raise
    except Exception as exc:
        logger.error("Retrieval failed: %s", exc, exc_info=True)
        raise RetrievalError(f"Search failed: {exc}") from exc

    # ── 3. Reciprocal Rank Fusion (RRF) ──────────────────────────────────
    k = 60  # standard RRF constant
    rrf_scores: dict[str, float] = {}
    chunk_map: dict[str, dict] = {}

    # Vector contribution
    for rank, item in enumerate(vector_results, start=1):
        cid = item["id"]
        rrf_scores[cid] = rrf_scores.get(cid, 0) + settings.hybrid_vector_weight / (k + rank)
        chunk_map[cid] = item

    # BM25 contribution
    for rank, item in enumerate(bm25_results, start=1):
        cid = item["id"]
        rrf_scores[cid] = rrf_scores.get(cid, 0) + settings.hybrid_bm25_weight / (k + rank)
        if cid not in chunk_map:
            chunk_map[cid] = item

    # Sort by RRF score
    sorted_ids = sorted(rrf_scores, key=lambda cid: rrf_scores[cid], reverse=True)[:_rerank_n]

    if not sorted_ids:
        logger.info("No chunks matched query (empty retrieval)")
        return []

    # ── 4. Fetch document names for the final chunks ──────────────────────
    doc_ids = list({chunk_map[cid]["document_id"] for cid in sorted_ids})
    doc_resp = (
        sb.table("documents")
        .select("id, name")
        .in_("id", doc_ids)
        .execute()
    )
    doc_name_map = {d["id"]: d["name"] for d in (doc_resp.data or [])}

    # ── 5. Build result list ──────────────────────────────────────────────
    results: list[RetrievedChunk] = []
    for cid in sorted_ids:
        item = chunk_map[cid]
        results.append(
            RetrievedChunk(
                id=cid,
                document_id=item["document_id"],
                subject_id=item["subject_id"],
                content=item["content"],
                chunk_index=item.get("chunk_index", 0),
                page_number=item.get("page_number"),
                metadata=item.get("metadata", {}),
                score=rrf_scores[cid],
                document_name=doc_name_map.get(item["document_id"], "Unknown"),
            )
        )

    logger.info("Hybrid search returned %d chunks after RRF", len(results))
    return results
