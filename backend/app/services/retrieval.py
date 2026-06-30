"""Retrieval service — hardened hybrid vector + BM25 search with RRF fusion.

Improvements over v1:
- Independent error isolation: if one search leg fails, the other still contributes
- websearch_to_tsquery (Supabase RPC) for better natural-language BM25
- Context expansion: optionally fetch adjacent chunks for richer LLM context
- Configurable RRF constant (k) from settings
- Detailed diagnostic logging per search leg
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from app.config import settings
from app.core.exceptions import RetrievalError
from app.core.supabase import get_supabase_admin
from app.services.cache import get_cached_retrieval, set_cached_retrieval
from app.services.embeddings import embed_query
from app.services.reranker import rerank_chunks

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
    vector_rank: int | None = field(default=None, repr=False)
    bm25_rank: int | None = field(default=None, repr=False)


# ── Public API ────────────────────────────────────────────────────────────────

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
        top_k:      Number of candidates from each retrieval method.
        rerank_n:   Final number of chunks to return after RRF.

    Returns:
        Sorted list of RetrievedChunk (highest score first).
    """
    _top_k = top_k or settings.retrieval_top_k
    _rerank_n = rerank_n or settings.rerank_top_n
    sb = get_supabase_admin()

    # ── 0. Check retrieval cache ──────────────────────────────────────────
    cached = await get_cached_retrieval(query, user_id, subject_id, _top_k)
    if cached is not None:
        logger.info("Retrieval cache HIT (%d chunks)", len(cached))
        return [RetrievedChunk(**c) for c in cached]

    # ── 1. Vector search (independent — failure doesn't kill BM25) ────────
    vector_results: list[dict] = []
    try:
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
        vector_results = vector_resp.data or []
        if vector_results:
            top_sim = vector_results[0].get("similarity", 0)
            logger.info(
                "Vector search: %d results (top sim=%.4f)",
                len(vector_results), top_sim,
            )
        else:
            logger.info("Vector search: 0 results above threshold %.2f", settings.similarity_threshold)
    except Exception as exc:
        logger.warning("Vector search failed (BM25 will proceed): %s", exc, exc_info=True)

    # ── 2. BM25 keyword search (independent — failure doesn't kill vector) ─
    bm25_results: list[dict] = []
    try:
        bm25_resp = sb.rpc(
            "bm25_search",
            {
                "query_text": query,
                "filter_user_id": user_id,
                "filter_subject_id": subject_id,
                "match_count": _top_k,
            },
        ).execute()
        bm25_results = bm25_resp.data or []
        if bm25_results:
            top_rank = bm25_results[0].get("rank", 0)
            logger.info(
                "BM25 search: %d results (top rank=%.4f)",
                len(bm25_results), top_rank,
            )
        else:
            logger.info("BM25 search: 0 results for query")
    except Exception as exc:
        logger.warning("BM25 search failed (vector results will proceed): %s", exc, exc_info=True)

    # If both legs failed, raise
    if not vector_results and not bm25_results:
        logger.info("No chunks matched query from either search leg")
        return []

    # ── 3. Reciprocal Rank Fusion (RRF) ──────────────────────────────────
    rrf_k = settings.rrf_k
    rrf_scores: dict[str, float] = {}
    chunk_map: dict[str, dict] = {}
    vector_rank_map: dict[str, int] = {}
    bm25_rank_map: dict[str, int] = {}

    # Vector contribution
    for rank, item in enumerate(vector_results, start=1):
        cid = item["id"]
        rrf_scores[cid] = rrf_scores.get(cid, 0) + settings.hybrid_vector_weight / (rrf_k + rank)
        chunk_map[cid] = item
        vector_rank_map[cid] = rank

    # BM25 contribution
    for rank, item in enumerate(bm25_results, start=1):
        cid = item["id"]
        rrf_scores[cid] = rrf_scores.get(cid, 0) + settings.hybrid_bm25_weight / (rrf_k + rank)
        if cid not in chunk_map:
            chunk_map[cid] = item
        bm25_rank_map[cid] = rank

    # Sort by fused score — take more candidates for reranking
    rerank_pool_size = max(_rerank_n * 2, 10)  # 2x final count for reranker input
    rrf_sorted_ids = sorted(rrf_scores, key=lambda c: rrf_scores[c], reverse=True)[:rerank_pool_size]

    if not rrf_sorted_ids:
        return []

    # Log fusion diagnostics
    for cid in rrf_sorted_ids:
        v_rank = vector_rank_map.get(cid, "-")
        b_rank = bm25_rank_map.get(cid, "-")
        logger.debug(
            "RRF: chunk=%s  score=%.6f  vec_rank=%s  bm25_rank=%s",
            cid[:8], rrf_scores[cid], v_rank, b_rank,
        )

    # ── 4. Cross-encoder reranking ───────────────────────────────────────
    chunk_texts = {cid: chunk_map[cid]["content"] for cid in rrf_sorted_ids}
    reranked = await rerank_chunks(
        query=query,
        chunk_ids=rrf_sorted_ids,
        chunk_texts=chunk_texts,
        top_n=_rerank_n,
    )
    sorted_ids = [cid for cid, _score in reranked]
    reranker_scores = {cid: score for cid, score in reranked}

    # ── 5. Context expansion (fetch neighbor chunks) ─────────────────────
    expanded_map: dict[str, dict] = {}
    if settings.context_expansion_window > 0:
        try:
            adj_resp = sb.rpc(
                "get_adjacent_chunks",
                {
                    "chunk_ids": sorted_ids,
                    "window_size": settings.context_expansion_window,
                },
            ).execute()
            for adj in (adj_resp.data or []):
                expanded_map[adj["id"]] = adj
            if expanded_map:
                logger.info("Context expansion: +%d adjacent chunks", len(expanded_map))
        except Exception as exc:
            logger.warning("Context expansion failed (non-critical): %s", exc)

    # ── 6. Fetch document names ───────────────────────────────────────────
    all_chunks = {**chunk_map, **expanded_map}
    doc_ids = list({all_chunks[cid]["document_id"] for cid in list(sorted_ids) + list(expanded_map.keys())})
    try:
        doc_resp = (
            sb.table("documents")
            .select("id, name")
            .in_("id", doc_ids)
            .execute()
        )
        doc_name_map = {d["id"]: d["name"] for d in (doc_resp.data or [])}
    except Exception as exc:
        logger.warning("Doc name lookup failed: %s", exc)
        doc_name_map = {}

    # ── 7. Build result list (main chunks first, then expansions) ─────────
    results: list[RetrievedChunk] = []
    seen_ids: set[str] = set()

    # Primary ranked chunks (use reranker score if available, else RRF score)
    for cid in sorted_ids:
        item = chunk_map[cid]
        final_score = reranker_scores.get(cid, 0.0) or rrf_scores[cid]
        results.append(
            RetrievedChunk(
                id=cid,
                document_id=item["document_id"],
                subject_id=item["subject_id"],
                content=item["content"],
                chunk_index=item.get("chunk_index", 0),
                page_number=item.get("page_number"),
                metadata=item.get("metadata", {}),
                score=final_score,
                document_name=doc_name_map.get(item["document_id"], "Unknown"),
                vector_rank=vector_rank_map.get(cid),
                bm25_rank=bm25_rank_map.get(cid),
            )
        )
        seen_ids.add(cid)

    # Adjacent expansion chunks (sorted by document + chunk_index for coherence)
    expansion_items = sorted(expanded_map.values(), key=lambda x: (x["document_id"], x.get("chunk_index", 0)))
    for item in expansion_items:
        cid = item["id"]
        if cid in seen_ids:
            continue
        results.append(
            RetrievedChunk(
                id=cid,
                document_id=item["document_id"],
                subject_id=item["subject_id"],
                content=item["content"],
                chunk_index=item.get("chunk_index", 0),
                page_number=item.get("page_number"),
                metadata=item.get("metadata", {}),
                score=0.0,  # expansion chunks have no RRF score
                document_name=doc_name_map.get(item["document_id"], "Unknown"),
            )
        )
        seen_ids.add(cid)

    logger.info(
        "Hybrid search complete: %d primary + %d expanded = %d total chunks",
        len(sorted_ids), len(results) - len(sorted_ids), len(results),
    )

    # ── 8. Cache results ──────────────────────────────────────────────────
    if results:
        serializable = [
            {
                "id": c.id,
                "document_id": c.document_id,
                "subject_id": c.subject_id,
                "content": c.content,
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "metadata": c.metadata,
                "score": c.score,
                "document_name": c.document_name,
                "vector_rank": c.vector_rank,
                "bm25_rank": c.bm25_rank,
            }
            for c in results
        ]
        await set_cached_retrieval(query, user_id, subject_id, _top_k, serializable)

    return results
