"""Evaluation harness — runs hybrid_search against a golden test set and computes IR metrics.

Pipeline:
  1. Load golden_set.json
  2. For each query, call hybrid_search() (vector + BM25 + reranker)
  3. Compare retrieved chunk IDs against ground-truth relevant IDs
  4. Compute Recall@5, Precision@5, MRR, NDCG@5, Hit@5, latency stats
  5. Return structured EvalReport (+ per-query breakdown)

Usage:
  python -m eval.evaluate --user-id <UUID> [--golden-set golden_set.json]
                          [--k 5] [--output eval_report.json]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
import time
from pathlib import Path

# Add backend/ to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.retrieval import hybrid_search
from eval.metrics import EvalReport, QueryResult, compute_report

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger(__name__)


def load_golden_set(path: str) -> list[dict]:
    """Load golden set from JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    logger.info("Loaded %d queries from golden set", len(data))
    return data


async def run_evaluation(
    user_id: str,
    golden_set_path: str,
    k: int = 5,
    output_path: str | None = None,
    batch_delay: float = 1.0,
    max_queries: int | None = None,
) -> EvalReport:
    """Run full evaluation pipeline.

    Args:
        user_id:          Authenticated user UUID for retrieval.
        golden_set_path:  Path to golden_set.json.
        k:                Cutoff for @k metrics (default: 5).
        output_path:      Where to save the JSON report.
        batch_delay:      Seconds between queries (respects embedding rate limits).
        max_queries:       Limit queries for quick smoke tests.

    Returns:
        EvalReport with aggregate and per-query metrics.
    """
    golden_set = load_golden_set(golden_set_path)

    if max_queries:
        golden_set = golden_set[:max_queries]
        logger.info("Limited to %d queries for this run", max_queries)

    results: list[QueryResult] = []
    total = len(golden_set)

    for i, entry in enumerate(golden_set):
        query_id = entry["query_id"]
        query_text = entry["query"]
        relevant_ids = set(entry["relevant_chunk_ids"])
        subject_id = entry.get("subject_id")

        logger.info(
            "[%d/%d] q=%s  query='%s'  relevant=%d",
            i + 1, total, query_id, query_text[:60], len(relevant_ids),
        )

        # Time the retrieval
        t0 = time.perf_counter()
        try:
            chunks = await hybrid_search(
                query=query_text,
                user_id=user_id,
                subject_id=subject_id,
                top_k=max(k * 2, 10),  # fetch more to measure recall beyond k
            )
        except Exception as exc:
            logger.error("  Retrieval failed for %s: %s", query_id, exc)
            chunks = []
        latency_ms = (time.perf_counter() - t0) * 1000

        retrieved_ids = [c.id for c in chunks]
        retrieved_scores = [c.score for c in chunks]

        result = QueryResult(
            query_id=query_id,
            query_text=query_text,
            relevant_ids=relevant_ids,
            retrieved_ids=retrieved_ids,
            retrieved_scores=retrieved_scores,
            latency_ms=latency_ms,
        )
        results.append(result)

        # Log per-query hit/miss
        hits = relevant_ids & set(retrieved_ids[:k])
        status = "HIT" if hits else "MISS"
        logger.info(
            "  %s  latency=%.0fms  retrieved=%d  hits@%d=%d/%d",
            status, latency_ms, len(retrieved_ids), k, len(hits), len(relevant_ids),
        )

        # Rate limit protection — embedding API has 15 RPM
        if i < total - 1:
            await asyncio.sleep(batch_delay)

    # ── Compute aggregate metrics ─────────────────────────────────────────
    report = compute_report(results, k=k)

    logger.info("\n" + "=" * 60)
    logger.info("EVALUATION REPORT  (k=%d, n=%d queries)", k, total)
    logger.info("=" * 60)
    logger.info("  Recall@%d:     %.2f%%", k, report.recall_at_5 * 100)
    logger.info("  Precision@%d:  %.2f%%", k, report.precision_at_5 * 100)
    logger.info("  MRR:           %.4f", report.mrr)
    logger.info("  NDCG@%d:       %.4f", k, report.ndcg_at_5)
    logger.info("  Hit@%d:        %.2f%%", k, report.hit_at_5 * 100)
    logger.info("  Avg Latency:   %.0f ms", report.avg_latency_ms)
    logger.info("  P95 Latency:   %.0f ms", report.p95_latency_ms)
    logger.info("=" * 60)

    # PRD targets
    logger.info("\nPRD Target Compliance:")
    recall_pass = report.recall_at_5 >= 0.85
    precision_pass = report.precision_at_5 >= 0.70
    mrr_pass = report.mrr >= 0.75
    logger.info(
        "  Recall@5    ≥ 85%%:  %s (%.1f%%)",
        "PASS ✓" if recall_pass else "FAIL ✗", report.recall_at_5 * 100,
    )
    logger.info(
        "  Precision@5 ≥ 70%%:  %s (%.1f%%)",
        "PASS ✓" if precision_pass else "FAIL ✗", report.precision_at_5 * 100,
    )
    logger.info(
        "  MRR         ≥ 0.75: %s (%.4f)",
        "PASS ✓" if mrr_pass else "FAIL ✗", report.mrr,
    )

    # ── Save report ───────────────────────────────────────────────────────
    if output_path:
        report_data = {
            "summary": {
                "total_queries": report.total_queries,
                "k": k,
                f"recall@{k}": round(report.recall_at_5, 4),
                f"precision@{k}": round(report.precision_at_5, 4),
                "mrr": round(report.mrr, 4),
                f"ndcg@{k}": round(report.ndcg_at_5, 4),
                f"hit@{k}": round(report.hit_at_5, 4),
                "avg_latency_ms": round(report.avg_latency_ms, 1),
                "p95_latency_ms": round(report.p95_latency_ms, 1),
            },
            "prd_compliance": {
                "recall_at_5_pass": recall_pass,
                "precision_at_5_pass": precision_pass,
                "mrr_pass": mrr_pass,
            },
            "per_query": report.per_query,
        }
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        logger.info("\nReport saved to %s", out)

    return report


def main():
    parser = argparse.ArgumentParser(description="Run retrieval evaluation against golden test set")
    parser.add_argument("--user-id", required=True, help="User UUID for retrieval scope")
    parser.add_argument(
        "--golden-set",
        default=str(Path(__file__).parent / "golden_set.json"),
        help="Path to golden set JSON",
    )
    parser.add_argument("--k", type=int, default=5, help="Cutoff k for metrics (default: 5)")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).parent / "eval_report.json"),
        help="Output report JSON path",
    )
    parser.add_argument("--batch-delay", type=float, default=1.0, help="Delay between queries (s)")
    parser.add_argument("--max-queries", type=int, default=None, help="Limit queries for smoke test")
    args = parser.parse_args()

    asyncio.run(run_evaluation(
        user_id=args.user_id,
        golden_set_path=args.golden_set,
        k=args.k,
        output_path=args.output,
        batch_delay=args.batch_delay,
        max_queries=args.max_queries,
    ))


if __name__ == "__main__":
    main()
