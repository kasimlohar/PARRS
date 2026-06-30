"""Information Retrieval metrics for evaluating the RAG pipeline.

Supports:
- Recall@k:    fraction of relevant docs that appear in top-k
- Precision@k: fraction of top-k that are actually relevant
- MRR:         reciprocal rank of the first relevant result
- NDCG@k:     normalised discounted cumulative gain
- Hit@k:      binary — was any relevant doc in the top-k?
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class QueryResult:
    """Holds per-query evaluation artifacts."""

    query_id: str
    query_text: str
    relevant_ids: set[str]         # ground-truth chunk IDs
    retrieved_ids: list[str]       # ordered list of retrieved chunk IDs
    retrieved_scores: list[float] = field(default_factory=list)
    latency_ms: float = 0.0


def recall_at_k(result: QueryResult, k: int = 5) -> float:
    """Recall@k: |relevant ∩ top-k| / |relevant|."""
    if not result.relevant_ids:
        return 0.0
    top_k = set(result.retrieved_ids[:k])
    return len(result.relevant_ids & top_k) / len(result.relevant_ids)


def precision_at_k(result: QueryResult, k: int = 5) -> float:
    """Precision@k: |relevant ∩ top-k| / k."""
    top_k = set(result.retrieved_ids[:k])
    if k == 0:
        return 0.0
    return len(result.relevant_ids & top_k) / k


def reciprocal_rank(result: QueryResult) -> float:
    """MRR contribution: 1/rank of first relevant result (0 if none found)."""
    for rank, cid in enumerate(result.retrieved_ids, start=1):
        if cid in result.relevant_ids:
            return 1.0 / rank
    return 0.0


def hit_at_k(result: QueryResult, k: int = 5) -> float:
    """Hit@k: 1.0 if any relevant doc in top-k, else 0.0."""
    top_k = set(result.retrieved_ids[:k])
    return 1.0 if result.relevant_ids & top_k else 0.0


def ndcg_at_k(result: QueryResult, k: int = 5) -> float:
    """NDCG@k with binary relevance."""
    def dcg(ids: list[str], rel_set: set[str], k: int) -> float:
        total = 0.0
        for i, cid in enumerate(ids[:k]):
            if cid in rel_set:
                total += 1.0 / math.log2(i + 2)  # i+2 because rank starts at 1
        return total

    actual_dcg = dcg(result.retrieved_ids, result.relevant_ids, k)
    # Ideal DCG: all relevant docs at the top
    ideal_count = min(len(result.relevant_ids), k)
    ideal_ids = ["rel"] * ideal_count
    ideal_rel = set(ideal_ids)
    ideal_dcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_count))

    if ideal_dcg == 0.0:
        return 0.0
    return actual_dcg / ideal_dcg


@dataclass
class EvalReport:
    """Aggregate metrics over a query set."""

    total_queries: int = 0
    recall_at_5: float = 0.0
    precision_at_5: float = 0.0
    mrr: float = 0.0
    ndcg_at_5: float = 0.0
    hit_at_5: float = 0.0
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0

    # Per-query breakdown (optional)
    per_query: list[dict] = field(default_factory=list)


def compute_report(results: list[QueryResult], k: int = 5) -> EvalReport:
    """Compute aggregate IR metrics across all query results."""
    n = len(results)
    if n == 0:
        return EvalReport()

    recalls = [recall_at_k(r, k) for r in results]
    precisions = [precision_at_k(r, k) for r in results]
    mrrs = [reciprocal_rank(r) for r in results]
    ndcgs = [ndcg_at_k(r, k) for r in results]
    hits = [hit_at_k(r, k) for r in results]
    latencies = sorted([r.latency_ms for r in results])

    per_query = []
    for i, r in enumerate(results):
        per_query.append({
            "query_id": r.query_id,
            "query": r.query_text,
            "relevant_count": len(r.relevant_ids),
            "retrieved_count": len(r.retrieved_ids),
            f"recall@{k}": recalls[i],
            f"precision@{k}": precisions[i],
            "mrr": mrrs[i],
            f"ndcg@{k}": ndcgs[i],
            f"hit@{k}": hits[i],
            "latency_ms": r.latency_ms,
        })

    p95_idx = int(0.95 * n) - 1 if n > 1 else 0
    p95_idx = max(0, min(p95_idx, n - 1))

    return EvalReport(
        total_queries=n,
        recall_at_5=sum(recalls) / n,
        precision_at_5=sum(precisions) / n,
        mrr=sum(mrrs) / n,
        ndcg_at_5=sum(ndcgs) / n,
        hit_at_5=sum(hits) / n,
        avg_latency_ms=sum(latencies) / n,
        p95_latency_ms=latencies[p95_idx],
        per_query=per_query,
    )
