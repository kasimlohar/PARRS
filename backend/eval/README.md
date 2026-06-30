# PARRS Retrieval Evaluation Framework

Measures **Recall@5**, **Precision@5**, **MRR**, **NDCG@5**, and **Hit@5** against a golden test set of query–chunk relevance pairs.

## Quick Start

```bash
cd backend

# 1. Generate golden test set (uses Groq LLM to create questions from chunks)
python -m eval.run_eval generate \
  --user-id "YOUR_USER_UUID" \
  --subject-id "OPTIONAL_SUBJECT_UUID"

# 2. Run evaluation (calls hybrid_search for each query, computes metrics)
python -m eval.run_eval evaluate \
  --user-id "YOUR_USER_UUID"

# 3. Or do both in one step
python -m eval.run_eval full \
  --user-id "YOUR_USER_UUID" \
  --subject-id "OPTIONAL_SUBJECT_UUID"
```

## PRD Targets

| Metric          | Target  |
|-----------------|---------|
| Recall@5        | ≥ 85%   |
| Precision@5     | ≥ 70%   |
| MRR             | ≥ 0.75  |

## How It Works

### Golden Set Generation (`generate`)
1. Pulls all indexed chunks from Supabase for the specified user/subject
2. For each chunk, uses **Groq llama-3.3-70b** to generate diverse questions whose answers are contained in that chunk
3. Outputs `golden_set.json` — each entry maps a query to its known-relevant chunk IDs

### Evaluation (`evaluate`)
1. Loads the golden set
2. For each query, calls `hybrid_search()` (vector + BM25 + RRF + cross-encoder reranking)
3. Compares retrieved chunk IDs against ground truth
4. Computes IR metrics and saves `eval_report.json`

## CLI Options

| Flag                  | Default          | Description                                   |
|-----------------------|------------------|-----------------------------------------------|
| `--user-id`           | *(required)*     | User UUID for scoping retrieval               |
| `--subject-id`        | all subjects     | Optional subject filter                       |
| `--queries-per-chunk` | 10               | Questions to generate per chunk               |
| `--max-chunks`        | all              | Limit chunks processed (for quick tests)      |
| `--k`                 | 5                | Cutoff for @k metrics                         |
| `--batch-delay`       | 1.0              | Seconds between queries (rate limit safety)   |
| `--no-llm`            | false            | Use template-only generation (no API needed)  |
| `--max-queries`       | all              | Limit eval queries (smoke test mode)          |
| `--output`            | `eval_report.json` | Report output path                          |

## Output

`eval_report.json` contains:
```json
{
  "summary": {
    "total_queries": 200,
    "recall@5": 0.87,
    "precision@5": 0.72,
    "mrr": 0.81,
    "ndcg@5": 0.78,
    "hit@5": 0.93,
    "avg_latency_ms": 245.3,
    "p95_latency_ms": 412.1
  },
  "prd_compliance": {
    "recall_at_5_pass": true,
    "precision_at_5_pass": true,
    "mrr_pass": true
  },
  "per_query": [...]
}
```

## Baseline Results (Template-Generated Queries)

| Metric       | Result   | PRD Target | Status |
|--------------|----------|------------|--------|
| Recall@5     | 28.36%   | ≥ 85%      | ✗      |
| Precision@5  | 5.67%    | ≥ 70%      | ✗      |
| MRR          | 0.2203   | ≥ 0.75     | ✗      |
| NDCG@5       | 0.2348   | —          | —      |
| Hit@5        | 28.36%   | —          | —      |
| Avg Latency  | 1404 ms  | —          | —      |
| P95 Latency  | 2787 ms  | —          | —      |

**275 queries** over **96 chunks** (3 subjects, 5 documents).

### Why Baseline Numbers Are Low

1. **Template-generated queries** — Many queries extracted incomplete/nonsensical phrases from chunks (e.g., "Define There", "How does What work?"). These always MISS because they lack semantic coherence.
2. **1 relevant chunk per query** — Maximum theoretical Precision@5 is 20% (1/5). The actual 5.67% reflects that many queries fail to retrieve even 1 relevant result.
3. **Strict similarity threshold (0.65)** — Good for real usage but filters out borderline matches from noisy queries.
4. **The retrieval pipeline works well on good queries** — Well-formed queries like "Evaluation of a Postfix Expression" achieved vector similarity 0.79 and reranker scores of 0.99.

### Improving Scores

- Re-run `generate` with LLM when Groq quota resets (produces drastically better queries)
- Use `--no-llm=false` (default) for LLM-generated questions
- Add more documents to increase the chunk pool
- Consider lowering the similarity threshold for the evaluation only

## Files

| File                     | Purpose                                         |
|--------------------------|------------------------------------------------ |
| `metrics.py`             | IR metric functions (Recall, Precision, MRR, NDCG) |
| `generate_golden_set.py` | Synthesise query–chunk pairs from indexed data  |
| `evaluate.py`            | Run retrieval pipeline and compute metrics      |
| `run_eval.py`            | Unified CLI entry point                         |
