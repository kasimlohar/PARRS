"""Answer generation harness — produce (query, context, answer) triples for generation evaluation.

Pipeline:
  1. Load golden_set.json (or a subset)
  2. For each query, run hybrid_search() to retrieve context chunks
  3. Call generate_answer() (non-streaming) to get a complete answer
  4. Save triples to gen_answers.json for downstream groundedness/hallucination scoring

Usage:
  python -m eval.run_eval gen-answers --user-id <UUID> [--max-queries 50]
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.generation import generate_answer
from app.services.retrieval import hybrid_search

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger(__name__)


async def generate_answer_set(
    user_id: str,
    golden_set_path: str,
    output_path: str | None = None,
    max_queries: int | None = None,
    batch_delay: float = 4.0,
    mode: str = "normal",
    provider: str = "groq",
    model: str | None = None,
) -> list[dict]:
    """Generate answers for golden-set queries using the full RAG pipeline.

    Args:
        user_id:          User UUID for retrieval scoping.
        golden_set_path:  Path to golden_set.json.
        output_path:      Where to save the generated answer triples.
        max_queries:      Cap queries for cost/rate-limit control.
        batch_delay:      Delay (sec) between queries for rate-limit safety.
        mode:             Answer mode (default: "normal").
        provider:         LLM provider: "groq" or "gemini" (default: "groq").
        model:            LLM model override (default per provider).

    Returns:
        List of answer triples (query + context + answer + metadata).
    """
    with open(golden_set_path, "r", encoding="utf-8") as f:
        golden_set = json.load(f)
    logger.info("Loaded %d queries from golden set", len(golden_set))

    # Resume support: skip already-generated answers
    existing: list[dict] = []
    out_path = Path(output_path) if output_path else Path(__file__).parent / "gen_answers.json"
    done_ids: set[str] = set()
    if out_path.exists():
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
            done_ids = {e["query_id"] for e in existing}
            logger.info("Resuming: %d answers already generated, skipping", len(done_ids))
        except Exception:
            existing = []

    # Filter out already-done and apply limit
    pending = [q for q in golden_set if q["query_id"] not in done_ids]
    if max_queries:
        pending = pending[:max_queries]
    logger.info("Will generate %d answers (mode=%s)", len(pending), mode)

    results = list(existing)
    total = len(pending)

    for i, entry in enumerate(pending):
        qid = entry["query_id"]
        query_text = entry["query"]
        subject_id = entry.get("subject_id")
        relevant_ids = entry["relevant_chunk_ids"]

        logger.info("[%d/%d] q=%s  query='%s'", i + 1, total, qid, query_text[:60])

        # ── Retrieve ──────────────────────────────────────────────────────
        t0 = time.perf_counter()
        try:
            chunks = await hybrid_search(
                query=query_text,
                user_id=user_id,
                subject_id=subject_id,
                top_k=3,
                rerank_n=3,
            )
        except Exception as exc:
            logger.error("  Retrieval failed: %s", exc)
            chunks = []
        retrieval_ms = (time.perf_counter() - t0) * 1000

        # Cap context to avoid TPM limits on small-quota models
        if len(chunks) > 4:
            chunks = chunks[:4]

        # ── Generate ─────────────────────────────────────────────────────
        t1 = time.perf_counter()
        answer_text = ""
        model_used = ""
        gen_error = ""

        # Provider → default model mapping
        _default_models = {
            "groq": "llama-3.1-8b-instant",
            "gemini": "gemini-2.5-flash",
        }

        if chunks:
            # Try with retries (Groq rate limit is per-minute, so wait and retry)
            _provider = provider
            _model = model or _default_models.get(provider, "")
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = await generate_answer(
                        query=query_text,
                        mode=mode,
                        chunks=chunks,
                        provider=_provider,
                        model=_model,
                    )
                    answer_text = response.answer
                    model_used = response.model_used
                    gen_error = ""
                    break
                except Exception as exc:
                    gen_error = str(exc)
                    is_rate_limit = "429" in str(exc) or "rate_limit" in str(exc).lower() or "RESOURCE_EXHAUSTED" in str(exc)
                    if is_rate_limit and attempt < max_retries - 1:
                        wait = 30 * (attempt + 1)
                        logger.warning(
                            "  %s rate-limited (attempt %d/%d), waiting %ds...",
                            _provider, attempt + 1, max_retries, wait,
                        )
                        await asyncio.sleep(wait)
                    else:
                        logger.error("  Generation failed (%s): %s", _provider, str(exc)[:200])
                        break
        else:
            gen_error = "no_chunks_retrieved"
        generation_ms = (time.perf_counter() - t1) * 1000

        # Build context strings for the judge
        context_texts = []
        for c in chunks[:5]:  # only primary chunks
            context_texts.append({
                "chunk_id": c.id,
                "document_name": c.document_name,
                "page_number": c.page_number,
                "content": c.content,
            })

        triple = {
            "query_id": qid,
            "query": query_text,
            "subject_id": subject_id,
            "relevant_chunk_ids": relevant_ids,
            "mode": mode,
            "context_chunks": context_texts,
            "answer": answer_text,
            "model_used": model_used,
            "retrieval_ms": round(retrieval_ms, 1),
            "generation_ms": round(generation_ms, 1),
            "chunk_count": len(chunks),
            "error": gen_error,
        }
        results.append(triple)

        # Incremental save
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        status = "OK" if answer_text else "FAIL"
        logger.info(
            "  %s  chunks=%d  answer_len=%d  retrieval=%.0fms  generation=%.0fms",
            status, len(chunks), len(answer_text), retrieval_ms, generation_ms,
        )

        # Only delay after LLM calls (skip delay for no-chunk queries)
        if i < total - 1 and answer_text:
            await asyncio.sleep(batch_delay)
        elif i < total - 1:
            await asyncio.sleep(1)  # brief pause for non-LLM queries

    logger.info("\nGenerated %d answers → %s", len(results), out_path)
    return results
