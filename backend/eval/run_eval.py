"""Unified CLI for retrieval evaluation.

Commands:
  generate   — Create golden test set from existing chunks (uses Groq LLM)
  evaluate   — Run retrieval pipeline against golden set, compute IR metrics
  full       — Generate + evaluate in one step

Examples:
  # Generate golden set
  cd backend
  python -m eval.run_eval generate --user-id <UUID>

  # Run evaluation
  python -m eval.run_eval evaluate --user-id <UUID>

  # Full pipeline
  python -m eval.run_eval full --user-id <UUID> --subject-id <UUID>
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

    args = parser.parse_args()
    asyncio.run(args.func(args))


if __name__ == "__main__":
    main()
