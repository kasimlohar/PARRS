"""Golden test-set generator — synthesise query-chunk relevance pairs.

Strategy:
  1. Pull all chunks from Supabase for a given user + subject
  2. For each chunk, ask an LLM (Groq) to generate N diverse questions
     whose answers live *within* that chunk
  3. Store as a JSON golden-set file:
     [
       {
         "query_id": "q_001",
         "query": "What is gradient descent?",
         "relevant_chunk_ids": ["<uuid>"],
         "source_chunk_content": "...",          # for audit
         "difficulty": "factual|conceptual|applied",
         "subject_id": "<uuid>"
       },
       ...
     ]

Usage:
  python -m eval.generate_golden_set --user-id <UUID> [--subject-id <UUID>]
                                       [--queries-per-chunk 10] [--output golden_set.json]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import random
import sys
import uuid
from pathlib import Path

# Add backend/ to sys.path so `app.*` imports resolve
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from groq import AsyncGroq

from app.config import settings
from app.core.supabase import get_supabase_admin

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
logger = logging.getLogger(__name__)

# ── LLM question generation prompt ───────────────────────────────────────────

QUESTION_GEN_PROMPT = """\
You are an expert academic question writer. Given a passage from a student's study notes, \
generate exactly {n} diverse questions whose answers are fully contained within the passage.

Rules:
1. Mix question types: factual recall, conceptual understanding, and applied/analytical.
2. Each question must be directly answerable from the passage alone.
3. Questions should be phrased as a student would type them into a search box.
4. Vary length: some short (4-8 words), some medium (8-15 words).
5. Do NOT repeat the same question with slight rewording.
6. Do NOT include the answer — only the question.

Output format: Return a JSON array of objects:
[
  {{"question": "...", "difficulty": "factual"}},
  {{"question": "...", "difficulty": "conceptual"}},
  ...
]

PASSAGE:
\"\"\"
{content}
\"\"\"
"""


async def _generate_questions(
    groq_client: AsyncGroq,
    chunk_content: str,
    n: int = 10,
    max_retries: int = 3,
) -> list[dict]:
    """Use Groq LLM to generate questions from a single chunk.

    Includes exponential backoff for 429 rate-limit errors.
    """
    prompt = QUESTION_GEN_PROMPT.format(n=n, content=chunk_content)

    for attempt in range(max_retries):
        try:
            resp = await groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=2048,
                response_format={"type": "json_object"},
            )
            raw = resp.choices[0].message.content or "[]"

            # Parse — handle both {"questions": [...]} and raw [...]
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                # Try common keys
                for key in ("questions", "data", "items", "result"):
                    if key in parsed and isinstance(parsed[key], list):
                        return parsed[key]
                # Fall back to first list-value
                for v in parsed.values():
                    if isinstance(v, list):
                        return v
                return []
            elif isinstance(parsed, list):
                return parsed
            return []

        except Exception as exc:
            exc_str = str(exc)
            if "429" in exc_str or "rate" in exc_str.lower():
                backoff = (2 ** attempt) * 5 + random.uniform(1, 3)
                logger.warning(
                    "Groq 429 rate limit (attempt %d/%d), backing off %.1fs",
                    attempt + 1, max_retries, backoff,
                )
                await asyncio.sleep(backoff)
                continue
            logger.warning("Question generation failed for chunk: %s", exc)
            return []

    logger.warning("Exhausted retries for chunk — skipping")
    return []


def _generate_questions_template(chunk_content: str, n: int = 3) -> list[dict]:
    """Fallback: generate questions from chunk content using keyword extraction.

    No LLM needed — extracts key phrases and wraps them in question templates.
    Produces lower-quality queries than LLM but works offline & instantly.
    """
    import re

    # Extract meaningful sentences (not too short, not too long)
    sentences = [
        s.strip() for s in re.split(r'[.!?\n]', chunk_content)
        if 20 < len(s.strip()) < 200
    ]
    if not sentences:
        return []

    # Extract key noun phrases / terms (simple heuristic)
    # Look for phrases after "is", "are", "means", "refers to", etc.
    definition_patterns = [
        r'(\w[\w\s]{2,30})\s+(?:is|are|was|were)\s+(?:a|an|the)?\s*(\w[\w\s]{5,60})',
        r'(\w[\w\s]{2,30})\s+(?:means?|refers?\s+to|involves?)\s+(\w[\w\s]{5,60})',
    ]

    templates = [
        ("What is {term}?", "factual"),
        ("Explain {term}", "conceptual"),
        ("How does {term} work?", "conceptual"),
        ("Define {term}", "factual"),
        ("What are the key aspects of {term}?", "applied"),
        ("Describe {term} in detail", "conceptual"),
    ]

    questions: list[dict] = []
    terms_used: set[str] = set()

    # Try definition-pattern extraction first
    for pattern in definition_patterns:
        for match in re.finditer(pattern, chunk_content, re.IGNORECASE):
            term = match.group(1).strip()
            if len(term) < 3 or term.lower() in terms_used:
                continue
            terms_used.add(term.lower())
            tmpl, diff = random.choice(templates)
            questions.append({
                "question": tmpl.format(term=term),
                "difficulty": diff,
            })
            if len(questions) >= n:
                break
        if len(questions) >= n:
            break

    # If not enough, use sentence-based questions
    if len(questions) < n:
        for sent in sentences:
            if len(questions) >= n:
                break
            # Extract first 3-5 words as a "topic"
            words = sent.split()[:5]
            topic = " ".join(words).rstrip(",;:")
            if topic.lower() in terms_used:
                continue
            terms_used.add(topic.lower())
            tmpl, diff = random.choice(templates)
            questions.append({
                "question": tmpl.format(term=topic),
                "difficulty": diff,
            })

    return questions[:n]


async def fetch_chunks(
    user_id: str,
    subject_id: str | None = None,
) -> list[dict]:
    """Fetch all chunks for a user (optionally filtered by subject)."""
    sb = get_supabase_admin()
    query = (
        sb.table("chunks")
        .select("id, document_id, subject_id, content, chunk_index, page_number, metadata")
        .eq("user_id", user_id)
    )
    if subject_id:
        query = query.eq("subject_id", subject_id)

    # Paginate — Supabase defaults to 1000 rows per page
    all_chunks: list[dict] = []
    offset = 0
    page_size = 1000
    while True:
        resp = query.range(offset, offset + page_size - 1).execute()
        rows = resp.data or []
        all_chunks.extend(rows)
        if len(rows) < page_size:
            break
        offset += page_size

    return all_chunks


async def generate_golden_set(
    user_id: str,
    subject_id: str | None = None,
    queries_per_chunk: int = 10,
    output_path: str = "golden_set.json",
    max_chunks: int | None = None,
    no_llm: bool = False,
) -> list[dict]:
    """Main pipeline: fetch chunks → generate questions → save golden set.

    Saves progress incrementally and supports resuming from a partial run.
    If no_llm=True, uses template-based generation only (no API calls).
    """
    logger.info("Fetching chunks for user=%s subject=%s", user_id, subject_id)
    chunks = await fetch_chunks(user_id, subject_id)
    logger.info("Found %d chunks", len(chunks))

    if not chunks:
        logger.error("No chunks found — cannot generate golden set")
        return []

    if max_chunks:
        chunks = chunks[:max_chunks]

    # Calculate how many questions per chunk to reach ~200 total
    total_target = 200
    actual_qpc = max(queries_per_chunk, total_target // max(len(chunks), 1))
    actual_qpc = min(actual_qpc, 20)  # cap at 20 per chunk

    # ── Check for existing progress (resume support) ──────────────────────
    output = Path(output_path)
    golden_set: list[dict] = []
    processed_chunk_ids: set[str] = set()

    if output.exists():
        try:
            with open(output, "r", encoding="utf-8") as f:
                golden_set = json.load(f)
            processed_chunk_ids = {
                cid
                for entry in golden_set
                for cid in entry.get("relevant_chunk_ids", [])
            }
            logger.info(
                "Resuming: found %d existing queries from %d chunks",
                len(golden_set), len(processed_chunk_ids),
            )
        except Exception:
            golden_set = []

    remaining_chunks = [c for c in chunks if c["id"] not in processed_chunk_ids]
    logger.info(
        "Generating %d questions per chunk (%d remaining chunks, %d already done) → target ~%d queries",
        actual_qpc, len(remaining_chunks), len(processed_chunk_ids),
        actual_qpc * len(chunks),
    )

    groq_client = AsyncGroq(api_key=settings.groq_api_key) if not no_llm else None
    query_counter = len(golden_set)

    for i, chunk in enumerate(remaining_chunks):
        logger.info(
            "Processing chunk %d/%d (id=%s, %d chars)",
            i + 1, len(remaining_chunks), chunk["id"][:8], len(chunk["content"]),
        )

        # Skip very short chunks (< 50 chars) — not enough content for questions
        if len(chunk["content"].strip()) < 50:
            logger.info("  Skipping — too short (%d chars)", len(chunk["content"]))
            continue

        questions: list[dict] = []
        if groq_client:
            questions = await _generate_questions(groq_client, chunk["content"], n=actual_qpc)

        # Fallback: if LLM failed/disabled, use template-based generation
        if not questions:
            questions = _generate_questions_template(chunk["content"], n=actual_qpc)
            if questions and groq_client:
                logger.info("  Used template fallback: %d questions", len(questions))

        for q in questions:
            query_counter += 1
            golden_set.append({
                "query_id": f"q_{query_counter:04d}",
                "query": q.get("question", q.get("query", "")),
                "relevant_chunk_ids": [chunk["id"]],
                "source_chunk_content": chunk["content"][:500],  # truncated for audit
                "difficulty": q.get("difficulty", "unknown"),
                "subject_id": chunk["subject_id"],
                "document_id": chunk["document_id"],
                "chunk_index": chunk.get("chunk_index", 0),
            })

        # Save progress after each chunk (incremental)
        output.parent.mkdir(parents=True, exist_ok=True)
        with open(output, "w", encoding="utf-8") as f:
            json.dump(golden_set, f, indent=2, ensure_ascii=False)

        # Delay between chunks to respect Groq rate limits (skip if no LLM)
        if groq_client:
            await asyncio.sleep(2.0)

    logger.info("Generated %d total queries from %d chunks", len(golden_set), len(chunks))
    logger.info("Golden set saved to %s", output)

    return golden_set


def main():
    parser = argparse.ArgumentParser(description="Generate golden test set for retrieval evaluation")
    parser.add_argument("--user-id", required=True, help="User UUID to fetch chunks for")
    parser.add_argument("--subject-id", default=None, help="Optional subject UUID filter")
    parser.add_argument("--queries-per-chunk", type=int, default=10, help="Questions per chunk (default: 10)")
    parser.add_argument("--max-chunks", type=int, default=None, help="Max chunks to process (for testing)")
    parser.add_argument("--no-llm", action="store_true", help="Use template-based generation only")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).parent / "golden_set.json"),
        help="Output JSON path",
    )
    args = parser.parse_args()
    asyncio.run(generate_golden_set(
        user_id=args.user_id,
        subject_id=args.subject_id,
        queries_per_chunk=args.queries_per_chunk,
        output_path=args.output,
        max_chunks=args.max_chunks,
        no_llm=args.no_llm,
    ))


if __name__ == "__main__":
    main()
