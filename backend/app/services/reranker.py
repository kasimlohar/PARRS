"""Cross-encoder reranking service using flashrank (ONNX-based, CPU-only).

Provides semantic re-scoring of candidate chunks after RRF fusion.
Gracefully degrades: if flashrank is unavailable or fails, returns
candidates in their original order.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any, Optional

from app.config import settings

logger = logging.getLogger(__name__)

# ── Lazy-loaded ranker singleton ──────────────────────────────────────────────
_ranker: Any = None
_ranker_init_attempted: bool = False


def _get_ranker() -> Any:
    """Lazy-load the flashrank Ranker. Returns None if unavailable."""
    global _ranker, _ranker_init_attempted

    if _ranker_init_attempted:
        return _ranker

    _ranker_init_attempted = True

    if not settings.reranker_enabled:
        logger.info("Reranker disabled via config")
        return None

    try:
        from flashrank import Ranker

        cache_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            ".cache",
            "flashrank",
        )
        os.makedirs(cache_dir, exist_ok=True)

        _ranker = Ranker(
            model_name=settings.reranker_model,
            cache_dir=cache_dir,
            max_length=settings.reranker_max_length,
        )
        logger.info(
            "Cross-encoder reranker loaded: %s (cache=%s)",
            settings.reranker_model,
            cache_dir,
        )
        return _ranker

    except ImportError:
        logger.warning(
            "flashrank not installed — reranking disabled. "
            "Install with: pip install flashrank"
        )
        return None
    except Exception as exc:
        logger.error("Failed to load reranker: %s", exc, exc_info=True)
        return None


async def rerank_chunks(
    query: str,
    chunk_ids: list[str],
    chunk_texts: dict[str, str],
    top_n: int | None = None,
) -> list[tuple[str, float]]:
    """Re-score chunks with a cross-encoder and return sorted (id, score) pairs.

    Args:
        query:       The user query.
        chunk_ids:   Ordered list of candidate chunk IDs (from RRF).
        chunk_texts: Mapping of chunk_id → content text.
        top_n:       Number of results to return (default: len(chunk_ids)).

    Returns:
        List of (chunk_id, reranker_score) tuples, highest score first.
        Falls back to original ordering with score=0.0 if reranking fails.
    """
    _top_n = top_n or len(chunk_ids)
    ranker = _get_ranker()

    if ranker is None or not chunk_ids:
        # Fallback: return original RRF order
        return [(cid, 0.0) for cid in chunk_ids[:_top_n]]

    try:
        from flashrank import RerankRequest

        # Build passages in flashrank format
        passages = [
            {"id": cid, "text": chunk_texts.get(cid, ""), "meta": {}}
            for cid in chunk_ids
            if chunk_texts.get(cid)  # skip empty
        ]

        if not passages:
            return [(cid, 0.0) for cid in chunk_ids[:_top_n]]

        request = RerankRequest(query=query, passages=passages)

        # Run cross-encoder in thread to avoid blocking async loop
        # (ONNX inference is CPU-bound)
        results = await asyncio.to_thread(ranker.rerank, request)

        # Extract (id, score), already sorted by score desc
        reranked = [(r["id"], float(r["score"])) for r in results[:_top_n]]

        if reranked:
            logger.info(
                "Reranker: %d → %d chunks (top=%.4f, bottom=%.4f)",
                len(passages),
                len(reranked),
                reranked[0][1],
                reranked[-1][1],
            )

        return reranked

    except Exception as exc:
        logger.warning("Reranking failed (using RRF order): %s", exc, exc_info=True)
        return [(cid, 0.0) for cid in chunk_ids[:_top_n]]
