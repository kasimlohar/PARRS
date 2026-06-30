"""Generation quality evaluator — groundedness scoring + hallucination detection.

Uses LLM-as-judge approach (Groq/Gemini) to evaluate each generated answer against
its source context chunks.

Metrics computed:
  - Groundedness score (0–5 scale per answer, aggregated to %)
  - Hallucination rate (fraction of answers containing fabricated claims)
  - Citation accuracy (fraction of answers with at least 1 valid citation)
  - Relevance score (does the answer actually address the question?)

PRD Targets:
  - Answer groundedness: ≥ 90%
  - Hallucination rate:  < 5%

Usage:
  python -m eval.run_eval gen-eval --user-id <UUID> [--max-queries 50]
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Load .env so GROQ_API_KEY / GEMINI_API_KEY are available
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger(__name__)

# ── Judge prompt templates ────────────────────────────────────────────────────

GROUNDEDNESS_PROMPT = """\
You are an expert evaluator assessing the quality of AI-generated answers for academic exam preparation.

## Task
Evaluate the following answer for **groundedness** and **hallucination**.

## Definitions
- **Grounded**: A claim is grounded if it can be directly supported by information in the provided context chunks.
- **Hallucination**: A claim is hallucinated if it presents specific facts, data, names, formulas, or assertions NOT found in the context.
- **Acceptable non-grounded content**: Transitional phrases ("In summary"), structural formatting, and logical connectors are NOT hallucinations.

## Context Chunks (Source Material)
{context}

## Student Question
{question}

## Generated Answer
{answer}

## Evaluation Instructions
Analyze the answer sentence by sentence. For each factual claim, determine if it is supported by the context.

Respond with EXACTLY this JSON format (no markdown, no extra text):
{{
  "groundedness_score": <1-5>,
  "groundedness_reasoning": "<brief explanation>",
  "hallucination_detected": <true|false>,
  "hallucinated_claims": ["<claim 1>", "<claim 2>"],
  "relevance_score": <1-5>,
  "relevance_reasoning": "<brief explanation>",
  "has_citation": <true|false>,
  "overall_quality": <1-5>
}}

## Scoring Rubric

### Groundedness (1-5)
- 5: Every factual claim is directly supported by the context
- 4: Nearly all claims supported; one minor unsupported detail
- 3: Most claims supported, but some notable unsupported statements
- 2: Significant unsupported claims mixed with grounded content
- 1: Mostly fabricated or unrelated to context

### Relevance (1-5)
- 5: Directly and completely answers the question using context
- 4: Answers the question well, minor gaps
- 3: Partially answers the question
- 2: Tangentially related
- 1: Does not address the question

### Overall Quality (1-5)
- 5: Excellent — accurate, well-structured, properly cited
- 4: Good — mostly accurate, minor issues
- 3: Adequate — usable but with notable gaps
- 2: Poor — significant issues
- 1: Unusable
"""

NO_ANSWER_JUDGMENT = {
    "groundedness_score": 0,
    "groundedness_reasoning": "No answer was generated (retrieval or generation failed)",
    "hallucination_detected": False,
    "hallucinated_claims": [],
    "relevance_score": 0,
    "relevance_reasoning": "No answer to evaluate",
    "has_citation": False,
    "overall_quality": 0,
}


# ── LLM Judge calls ──────────────────────────────────────────────────────────


async def _judge_with_groq(prompt: str, max_retries: int = 3) -> dict:
    """Call Groq LLM to judge an answer. Returns parsed JSON dict."""
    from groq import AsyncGroq

    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not set")

    client = AsyncGroq(api_key=api_key)

    for attempt in range(max_retries):
        try:
            resp = await client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are a strict academic evaluation judge. Respond ONLY with valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=1024,
            )
            text = resp.choices[0].message.content or ""
            return _parse_judge_response(text)

        except Exception as exc:
            if "rate_limit" in str(exc).lower() or "429" in str(exc):
                wait = (2 ** attempt) * 5
                logger.warning("Rate limited (attempt %d), waiting %ds...", attempt + 1, wait)
                await asyncio.sleep(wait)
            else:
                logger.error("Groq judge call failed: %s", exc)
                if attempt == max_retries - 1:
                    raise
                await asyncio.sleep(2)

    return NO_ANSWER_JUDGMENT.copy()


async def _judge_with_gemini(prompt: str, max_retries: int = 3) -> dict:
    """Call Gemini LLM to judge an answer. Returns parsed JSON dict."""
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")

    client = genai.Client(api_key=api_key)

    for attempt in range(max_retries):
        try:
            resp = await asyncio.to_thread(
                client.models.generate_content,
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction="You are a strict academic evaluation judge. Respond ONLY with valid JSON.",
                    temperature=0.1,
                    max_output_tokens=1024,
                ),
            )
            text = resp.text or ""
            return _parse_judge_response(text)

        except Exception as exc:
            if "429" in str(exc) or "quota" in str(exc).lower() or "rate" in str(exc).lower():
                wait = (2 ** attempt) * 5
                logger.warning("Rate limited (attempt %d), waiting %ds...", attempt + 1, wait)
                await asyncio.sleep(wait)
            else:
                logger.error("Gemini judge call failed: %s", exc)
                if attempt == max_retries - 1:
                    raise
                await asyncio.sleep(2)

    return NO_ANSWER_JUDGMENT.copy()


def _parse_judge_response(text: str) -> dict:
    """Extract JSON from LLM response, handling markdown code blocks."""
    # Strip markdown code fences if present
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in the text
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        logger.warning("Failed to parse judge response: %s", text[:200])
        return NO_ANSWER_JUDGMENT.copy()


# ── Main evaluation pipeline ─────────────────────────────────────────────────


async def run_generation_eval(
    answers_path: str,
    output_path: str | None = None,
    max_queries: int | None = None,
    batch_delay: float = 4.0,
    judge_provider: str = "groq",
) -> dict:
    """Evaluate generated answers for groundedness and hallucination.

    Args:
        answers_path:   Path to gen_answers.json.
        output_path:    Where to save gen_eval_report.json.
        max_queries:    Cap evaluations for cost control.
        batch_delay:    Delay between judge calls (rate limit safety).
        judge_provider: "groq" or "gemini".

    Returns:
        Summary dict with aggregate metrics.
    """
    with open(answers_path, "r", encoding="utf-8") as f:
        answers = json.load(f)
    logger.info("Loaded %d answer triples from %s", len(answers), answers_path)

    # Filter to answers that actually produced text
    scoreable = [a for a in answers if a.get("answer") and not a.get("error")]
    skipped = len(answers) - len(scoreable)
    if skipped:
        logger.info("Skipping %d entries with no answer or errors", skipped)

    if max_queries:
        scoreable = scoreable[:max_queries]
    logger.info("Will judge %d answers (provider=%s)", len(scoreable), judge_provider)

    judge_fn = _judge_with_groq if judge_provider == "groq" else _judge_with_gemini

    # Resume support
    out = Path(output_path) if output_path else Path(__file__).parent / "gen_eval_report.json"
    existing_judgments: list[dict] = []
    done_ids: set[str] = set()
    if out.exists():
        try:
            with open(out, "r", encoding="utf-8") as f:
                prev = json.load(f)
            existing_judgments = prev.get("judgments", [])
            done_ids = {j["query_id"] for j in existing_judgments}
            logger.info("Resuming: %d judgments already done, skipping", len(done_ids))
        except Exception:
            existing_judgments = []

    pending = [a for a in scoreable if a["query_id"] not in done_ids]
    logger.info("Pending judgments: %d", len(pending))

    judgments = list(existing_judgments)
    total = len(pending)

    for i, entry in enumerate(pending):
        qid = entry["query_id"]
        query = entry["query"]
        answer = entry["answer"]
        context_chunks = entry.get("context_chunks", [])

        # Build context text for the judge
        context_text = ""
        for ci, chunk in enumerate(context_chunks, 1):
            doc_name = chunk.get("document_name", "Unknown")
            page = chunk.get("page_number", "?")
            content = chunk.get("content", "")
            context_text += f"[Chunk {ci}: {doc_name}, p.{page}]\n{content}\n\n"

        if not context_text.strip():
            context_text = "(No context chunks retrieved)"

        logger.info(
            "[%d/%d] Judging q=%s  query='%s'  answer_len=%d",
            i + 1, total, qid, query[:50], len(answer),
        )

        # Build and send judge prompt
        prompt = GROUNDEDNESS_PROMPT.format(
            context=context_text,
            question=query,
            answer=answer,
        )

        t0 = time.perf_counter()
        try:
            judgment = await judge_fn(prompt)
        except Exception as exc:
            logger.error("  Judge failed: %s", exc)
            judgment = NO_ANSWER_JUDGMENT.copy()
        judge_ms = (time.perf_counter() - t0) * 1000

        judgment["query_id"] = qid
        judgment["query"] = query
        judgment["judge_latency_ms"] = round(judge_ms, 1)
        judgment["judge_provider"] = judge_provider
        judgments.append(judgment)

        g = judgment.get("groundedness_score", 0)
        h = judgment.get("hallucination_detected", False)
        logger.info(
            "  groundedness=%d/5  hallucination=%s  relevance=%d/5  quality=%d/5  %.0fms",
            g, "YES" if h else "no", judgment.get("relevance_score", 0),
            judgment.get("overall_quality", 0), judge_ms,
        )

        # Incremental save
        _save_report(judgments, answers, out)

        if i < total - 1:
            await asyncio.sleep(batch_delay)

    # ── Compute aggregate metrics ─────────────────────────────────────────
    report = _save_report(judgments, answers, out)

    # Log summary
    s = report["summary"]
    logger.info("\n" + "=" * 60)
    logger.info("GENERATION EVALUATION REPORT  (n=%d judged)", s["total_judged"])
    logger.info("=" * 60)
    logger.info("  Groundedness:       %.1f%% (avg %.2f/5)", s["groundedness_pct"], s["avg_groundedness"])
    logger.info("  Hallucination Rate: %.1f%%", s["hallucination_rate_pct"])
    logger.info("  Has Citation:       %.1f%%", s["citation_rate_pct"])
    logger.info("  Avg Relevance:      %.2f/5", s["avg_relevance"])
    logger.info("  Avg Quality:        %.2f/5", s["avg_quality"])
    logger.info("=" * 60)

    # PRD compliance
    logger.info("\nPRD Target Compliance:")
    ground_pass = s["groundedness_pct"] >= 90.0
    halluc_pass = s["hallucination_rate_pct"] < 5.0
    logger.info(
        "  Groundedness ≥ 90%%:      %s (%.1f%%)",
        "PASS ✓" if ground_pass else "FAIL ✗", s["groundedness_pct"],
    )
    logger.info(
        "  Hallucination < 5%%:      %s (%.1f%%)",
        "PASS ✓" if halluc_pass else "FAIL ✗", s["hallucination_rate_pct"],
    )

    return report


def _save_report(judgments: list[dict], answers: list[dict], out_path: Path) -> dict:
    """Compute summary from judgments and save to JSON."""
    scored = [j for j in judgments if j.get("groundedness_score", 0) > 0]
    n = len(scored)

    if n == 0:
        summary = {
            "total_answers": len(answers),
            "total_judged": 0,
            "groundedness_pct": 0.0,
            "avg_groundedness": 0.0,
            "hallucination_rate_pct": 0.0,
            "hallucination_count": 0,
            "citation_rate_pct": 0.0,
            "avg_relevance": 0.0,
            "avg_quality": 0.0,
        }
    else:
        groundedness_scores = [j["groundedness_score"] for j in scored]
        halluc_count = sum(1 for j in scored if j.get("hallucination_detected", False))
        citation_count = sum(1 for j in scored if j.get("has_citation", False))
        relevance_scores = [j.get("relevance_score", 0) for j in scored]
        quality_scores = [j.get("overall_quality", 0) for j in scored]

        # Groundedness %: fraction of answers with score >= 4 (out of 5)
        grounded_count = sum(1 for g in groundedness_scores if g >= 4)

        summary = {
            "total_answers": len(answers),
            "total_judged": n,
            "groundedness_pct": round(grounded_count / n * 100, 1),
            "avg_groundedness": round(sum(groundedness_scores) / n, 2),
            "hallucination_rate_pct": round(halluc_count / n * 100, 1),
            "hallucination_count": halluc_count,
            "citation_rate_pct": round(citation_count / n * 100, 1),
            "avg_relevance": round(sum(relevance_scores) / n, 2),
            "avg_quality": round(sum(quality_scores) / n, 2),
        }

    prd = {
        "groundedness_pass": summary["groundedness_pct"] >= 90.0,
        "hallucination_pass": summary["hallucination_rate_pct"] < 5.0,
    }

    report = {
        "summary": summary,
        "prd_compliance": prd,
        "judgments": judgments,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    return report
