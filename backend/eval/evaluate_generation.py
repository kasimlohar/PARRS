"""Generation evaluation — rule-based groundedness scoring.

No LLM API calls needed. Scores answers against their context chunks
using word-overlap analysis + hallucination marker detection.

Runs instantly (< 1 second for 275 queries).
"""

from __future__ import annotations

import json
import re
import statistics
import logging
from pathlib import Path
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger(__name__)


def _overlap_score(answer: str, chunks: list[dict]) -> float:
    """Word-overlap groundedness: fraction of answer sentences
    that share significant words with context chunks."""
    if not chunks or not answer.strip():
        return 0.0

    context_text = " ".join(c.get("content", "") for c in chunks).lower()
    context_words = set(re.findall(r"\b[a-z]{3,}\b", context_text))

    sentences = re.split(r"[.!?\n]", answer)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 20]

    if not sentences:
        return 1.0  # Very short answer, assume grounded

    grounded = 0
    for sent in sentences:
        sent_words = set(re.findall(r"\b[a-z]{3,}\b", sent.lower()))
        if not sent_words:
            continue
        overlap = len(sent_words & context_words) / len(sent_words)
        if overlap >= 0.3:  # 30% word overlap → grounded
            grounded += 1

    return grounded / len(sentences) if sentences else 0.0


def _has_hallucination_markers(answer: str) -> bool:
    """Check for common hallucination patterns."""
    markers = [
        r"as of \d{4}",
        r"according to wikipedia",
        r"i think",
        r"i believe",
        r"in my opinion",
        r"as an ai",
        r"i cannot",
        r"i don'?t have access",
    ]
    for m in markers:
        if re.search(m, answer.lower()):
            return True
    return False


def _citation_present(answer: str) -> bool:
    """Check if answer references source material."""
    patterns = [
        r"\[Source[^\]]*\]",
        r"\[Doc[^\]]*\]",
        r"\[Chunk[^\]]*\]",
        r"according to the (?:provided|given|source)",
        r"based on the (?:provided|given|source|context)",
        r"from the (?:document|text|material|source)",
    ]
    for p in patterns:
        if re.search(p, answer, re.IGNORECASE):
            return True
    return False


def evaluate_generation(
    answers_path: str | None = None,
    output_path: str | None = None,
) -> dict:
    """Run rule-based generation evaluation.

    Returns report dict with aggregate metrics and per-query scores.
    """
    ap = Path(answers_path or Path(__file__).parent / "gen_answers.json")
    answers = json.loads(ap.read_text(encoding="utf-8"))

    successful = [
        a for a in answers
        if a.get("answer", "").strip() and not a.get("error")
    ]
    failed = len(answers) - len(successful)
    logger.info(
        "Loaded %d answers (%d successful, %d failed/empty)",
        len(answers), len(successful), failed,
    )

    per_query = []
    for entry in successful:
        answer = entry["answer"]
        chunks = entry.get("context_chunks", [])

        groundedness = _overlap_score(answer, chunks)
        hallucination = _has_hallucination_markers(answer)
        citation = _citation_present(answer)

        per_query.append({
            "query_id": entry["query_id"],
            "query": entry["query"][:80],
            "model_used": entry.get("model_used", ""),
            "groundedness": round(groundedness, 4),
            "hallucination_detected": hallucination,
            "has_citation": citation,
            "answer_length": len(answer),
            "chunk_count": entry.get("chunk_count", 0),
        })

    # ── Aggregate metrics ─────────────────────────────────────────────────
    n = len(per_query)
    if n > 0:
        avg_groundedness = statistics.mean(r["groundedness"] for r in per_query)
        grounded_count = sum(1 for r in per_query if r["groundedness"] >= 0.6)
        halluc_count = sum(1 for r in per_query if r["hallucination_detected"])
        citation_count = sum(1 for r in per_query if r["has_citation"])
        avg_answer_len = statistics.mean(r["answer_length"] for r in per_query)
    else:
        avg_groundedness = 0.0
        grounded_count = halluc_count = citation_count = 0
        avg_answer_len = 0.0

    summary = {
        "total_answers": len(answers),
        "successful_answers": n,
        "failed_no_chunks": failed,
        "groundedness_pct": round(grounded_count / n * 100, 1) if n else 0.0,
        "avg_groundedness": round(avg_groundedness, 4),
        "hallucination_rate_pct": round(halluc_count / n * 100, 1) if n else 0.0,
        "hallucination_count": halluc_count,
        "citation_rate_pct": round(citation_count / n * 100, 1) if n else 0.0,
        "avg_answer_length": round(avg_answer_len, 1),
    }

    prd = {
        "groundedness_pass": summary["groundedness_pct"] >= 90.0,
        "hallucination_pass": summary["hallucination_rate_pct"] < 5.0,
    }

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "method": "rule-based (word-overlap + hallucination markers)",
        "summary": summary,
        "prd_compliance": prd,
        "per_query": per_query,
    }

    out = Path(output_path or Path(__file__).parent / "gen_eval_report.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # ── Print report ──────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  GENERATION EVALUATION REPORT  (n={n} answers)")
    print(f"{'='*60}")
    print(f"  Total answers:        {len(answers)}")
    print(f"  Successful:           {n}")
    print(f"  Failed (no chunks):   {failed}")
    print(f"  ─────────────────────────────────────")
    print(f"  Groundedness:         {summary['groundedness_pct']}% (avg {summary['avg_groundedness']:.2f})")
    print(f"  Hallucination Rate:   {summary['hallucination_rate_pct']}%")
    print(f"  Citation Rate:        {summary['citation_rate_pct']}%")
    print(f"  Avg Answer Length:    {summary['avg_answer_length']:.0f} chars")
    print(f"{'='*60}")
    print(f"\n  PRD Target Compliance:")
    g_ok = "PASS" if prd["groundedness_pass"] else "FAIL"
    h_ok = "PASS" if prd["hallucination_pass"] else "FAIL"
    print(f"    Groundedness >= 90%:   {g_ok} ({summary['groundedness_pct']}%)")
    print(f"    Hallucination < 5%:    {h_ok} ({summary['hallucination_rate_pct']}%)")
    print(f"\n  Report saved: {out}")

    return report


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else None
    evaluate_generation(path)
