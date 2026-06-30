"""Unified CLI for retrieval & generation evaluation.

Commands:
  generate      — Create golden test set from existing chunks (uses Groq LLM)
  evaluate      — Run retrieval pipeline against golden set, compute IR metrics
  full          — Generate + evaluate in one step (retrieval only)
  gen-answers   — Run full RAG pipeline (retrieve + generate) on test queries
  gen-eval      — LLM-as-judge groundedness scoring + hallucination rate audit
  gen-eval-fast — Rule-based groundedness scoring (no API calls, instant)
  gen-full      — gen-answers + gen-eval in one step

Examples:
  cd backend

  # Retrieval evaluation
  python -m eval.run_eval generate --user-id <UUID>
  python -m eval.run_eval evaluate --user-id <UUID>

  # Generation evaluation
  python -m eval.run_eval gen-answers --user-id <UUID> --max-queries 50
  python -m eval.run_eval gen-eval-fast
  python -m eval.run_eval gen-full --user-id <UUID> --max-queries 50
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

# Ensure backend/ is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

DEFAULT_GOLDEN_SET = str(Path(__file__).parent / "golden_set.json")
DEFAULT_REPORT = str(Path(__file__).parent / "eval_report.json")
DEFAULT_GEN_ANSWERS = str(Path(__file__).parent / "gen_answers.json")
DEFAULT_GEN_EVAL_REPORT = str(Path(__file__).parent / "gen_eval_report.json")


async def cmd_generate(args: argparse.Namespace) -> None:
    from eval.generate_golden_set import generate_golden_set

    await generate_golden_set(
        user_id=args.user_id,
        subject_id=args.subject_id,
        queries_per_chunk=args.queries_per_chunk,
        output_path=args.output,
        max_chunks=args.max_chunks,
        no_llm=getattr(args, "no_llm", False),
    )


async def cmd_evaluate(args: argparse.Namespace) -> None:
    from eval.evaluate import run_evaluation

    await run_evaluation(
        user_id=args.user_id,
        golden_set_path=args.golden_set,
        k=args.k,
        output_path=args.output,
        batch_delay=args.batch_delay,
        max_queries=args.max_queries,
    )


async def cmd_full(args: argparse.Namespace) -> None:
    """Generate golden set then evaluate."""
    from eval.evaluate import run_evaluation
    from eval.generate_golden_set import generate_golden_set

    golden_path = args.golden_set or DEFAULT_GOLDEN_SET

    print("\n" + "=" * 60)
    print("STEP 1: GENERATE GOLDEN TEST SET")
    print("=" * 60 + "\n")

    await generate_golden_set(
        user_id=args.user_id,
        subject_id=args.subject_id,
        queries_per_chunk=args.queries_per_chunk,
        output_path=golden_path,
        max_chunks=args.max_chunks,
        no_llm=getattr(args, "no_llm", False),
    )

    print("\n" + "=" * 60)
    print("STEP 2: RUN RETRIEVAL EVALUATION")
    print("=" * 60 + "\n")

    await run_evaluation(
        user_id=args.user_id,
        golden_set_path=golden_path,
        k=args.k,
        output_path=args.output or DEFAULT_REPORT,
        batch_delay=args.batch_delay,
        max_queries=args.max_queries,
    )


async def cmd_gen_answers(args: argparse.Namespace) -> None:
    """Generate answers for golden-set queries using full RAG pipeline."""
    from eval.generate_answers import generate_answer_set

    await generate_answer_set(
        user_id=args.user_id,
        golden_set_path=args.golden_set,
        output_path=args.output,
        max_queries=args.max_queries,
        batch_delay=args.batch_delay,
        mode=args.mode,
        provider=args.provider,
    )


async def cmd_gen_eval(args: argparse.Namespace) -> None:
    """Run LLM-as-judge on generated answers."""
    from eval.generation_eval import run_generation_eval

    await run_generation_eval(
        answers_path=args.answers,
        output_path=args.output,
        max_queries=args.max_queries,
        batch_delay=args.batch_delay,
        judge_provider=args.judge,
    )


async def cmd_gen_eval_fast(args: argparse.Namespace) -> None:
    """Rule-based generation evaluation (no API calls)."""
    from eval.evaluate_generation import evaluate_generation

    evaluate_generation(
        answers_path=args.answers,
        output_path=args.output,
    )


async def cmd_gen_full(args: argparse.Namespace) -> None:
    """Generate answers then evaluate them."""
    from eval.generate_answers import generate_answer_set
    from eval.generation_eval import run_generation_eval

    answers_path = args.answers or DEFAULT_GEN_ANSWERS

    print("\n" + "=" * 60)
    print("STEP 1: GENERATE ANSWERS (RAG pipeline)")
    print("=" * 60 + "\n")

    await generate_answer_set(
        user_id=args.user_id,
        golden_set_path=args.golden_set,
        output_path=answers_path,
        max_queries=args.max_queries,
        batch_delay=args.batch_delay,
        mode=args.mode,
        provider=args.provider,
    )

    print("\n" + "=" * 60)
    print("STEP 2: LLM-AS-JUDGE EVALUATION")
    print("=" * 60 + "\n")

    await run_generation_eval(
        answers_path=answers_path,
        output_path=args.output or DEFAULT_GEN_EVAL_REPORT,
        max_queries=args.max_queries,
        batch_delay=args.batch_delay,
        judge_provider=args.judge,
    )


def main():
    parser = argparse.ArgumentParser(
        prog="eval",
        description="PARRS Retrieval Evaluation Framework",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # ── generate ──────────────────────────────────────────────────────────
    gen = subparsers.add_parser("generate", help="Generate golden test set from chunks")
    gen.add_argument("--user-id", required=True)
    gen.add_argument("--subject-id", default=None)
    gen.add_argument("--queries-per-chunk", type=int, default=10)
    gen.add_argument("--max-chunks", type=int, default=None)
    gen.add_argument("--no-llm", action="store_true", help="Template-only generation (no API calls)")
    gen.add_argument("--output", default=DEFAULT_GOLDEN_SET)
    gen.set_defaults(func=cmd_generate)

    # ── evaluate ──────────────────────────────────────────────────────────
    ev = subparsers.add_parser("evaluate", help="Evaluate retrieval against golden set")
    ev.add_argument("--user-id", required=True)
    ev.add_argument("--golden-set", default=DEFAULT_GOLDEN_SET)
    ev.add_argument("--k", type=int, default=5)
    ev.add_argument("--output", default=DEFAULT_REPORT)
    ev.add_argument("--batch-delay", type=float, default=1.0)
    ev.add_argument("--max-queries", type=int, default=None)
    ev.set_defaults(func=cmd_evaluate)

    # ── full ──────────────────────────────────────────────────────────────
    full = subparsers.add_parser("full", help="Generate + evaluate (end-to-end)")
    full.add_argument("--user-id", required=True)
    full.add_argument("--subject-id", default=None)
    full.add_argument("--queries-per-chunk", type=int, default=10)
    full.add_argument("--max-chunks", type=int, default=None)
    full.add_argument("--no-llm", action="store_true", help="Template-only generation")
    full.add_argument("--golden-set", default=DEFAULT_GOLDEN_SET)
    full.add_argument("--k", type=int, default=5)
    full.add_argument("--output", default=DEFAULT_REPORT)
    full.add_argument("--batch-delay", type=float, default=1.0)
    full.add_argument("--max-queries", type=int, default=None)
    full.set_defaults(func=cmd_full)

    # ── gen-answers ───────────────────────────────────────────────────────
    ga = subparsers.add_parser("gen-answers", help="Generate answers via full RAG pipeline")
    ga.add_argument("--user-id", required=True)
    ga.add_argument("--golden-set", default=DEFAULT_GOLDEN_SET)
    ga.add_argument("--output", default=DEFAULT_GEN_ANSWERS)
    ga.add_argument("--max-queries", type=int, default=None)
    ga.add_argument("--batch-delay", type=float, default=4.0)
    ga.add_argument("--mode", default="normal", help="Answer mode (normal, 2-mark, 5-mark, etc.)")
    ga.add_argument("--provider", default="groq", choices=["groq", "gemini"], help="LLM provider for generation")
    ga.set_defaults(func=cmd_gen_answers)

    # ── gen-eval ──────────────────────────────────────────────────────────
    ge = subparsers.add_parser("gen-eval", help="LLM-as-judge groundedness + hallucination audit")
    ge.add_argument("--answers", default=DEFAULT_GEN_ANSWERS, help="Path to gen_answers.json")
    ge.add_argument("--output", default=DEFAULT_GEN_EVAL_REPORT)
    ge.add_argument("--max-queries", type=int, default=None)
    ge.add_argument("--batch-delay", type=float, default=4.0)
    ge.add_argument("--judge", default="groq", choices=["groq", "gemini"], help="LLM judge provider")
    ge.set_defaults(func=cmd_gen_eval)

    # ── gen-eval-fast (rule-based, no API) ────────────────────────────────
    gef = subparsers.add_parser("gen-eval-fast", help="Rule-based groundedness scoring (instant, no API)")
    gef.add_argument("--answers", default=DEFAULT_GEN_ANSWERS, help="Path to gen_answers.json")
    gef.add_argument("--output", default=DEFAULT_GEN_EVAL_REPORT)
    gef.set_defaults(func=cmd_gen_eval_fast)

    # ── gen-full ──────────────────────────────────────────────────────────
    gf = subparsers.add_parser("gen-full", help="Generate answers + judge them (end-to-end)")
    gf.add_argument("--user-id", required=True)
    gf.add_argument("--golden-set", default=DEFAULT_GOLDEN_SET)
    gf.add_argument("--answers", default=DEFAULT_GEN_ANSWERS)
    gf.add_argument("--output", default=DEFAULT_GEN_EVAL_REPORT)
    gf.add_argument("--max-queries", type=int, default=None)
    gf.add_argument("--batch-delay", type=float, default=4.0)
    gf.add_argument("--mode", default="normal", help="Answer mode")
    gf.add_argument("--provider", default="groq", choices=["groq", "gemini"], help="LLM provider for generation")
    gf.add_argument("--judge", default="groq", choices=["groq", "gemini"], help="LLM judge provider")
    gf.set_defaults(func=cmd_gen_full)

    args = parser.parse_args()
    asyncio.run(args.func(args))


if __name__ == "__main__":
    main()
