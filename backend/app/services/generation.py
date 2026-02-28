"""LLM generation service — mode-aware prompt building + streaming support."""

from __future__ import annotations

import json
import logging
import time
from typing import AsyncIterator, Optional

from groq import AsyncGroq
from openai import AsyncAzureOpenAI, AsyncOpenAI

from app.config import settings
from app.models.chat import Citation, ConversationMessage, RAGQueryResponse
from app.services.retrieval import RetrievedChunk

logger = logging.getLogger(__name__)

# ── Clients (lazy init) ──────────────────────────────────────────────────────
_groq_client: Optional[AsyncGroq] = None
_openai_client: Optional[AsyncOpenAI] = None
_azure_client: Optional[AsyncAzureOpenAI] = None


def _get_groq() -> AsyncGroq:
    global _groq_client
    if _groq_client is None:
        _groq_client = AsyncGroq(api_key=settings.groq_api_key)
    return _groq_client


def _get_openai() -> AsyncOpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _openai_client


def _get_azure() -> AsyncAzureOpenAI:
    global _azure_client
    if _azure_client is None:
        _azure_client = AsyncAzureOpenAI(
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            azure_endpoint=settings.azure_openai_endpoint,
        )
    return _azure_client


# ── System prompts per mode ──────────────────────────────────────────────────

_SYSTEM_PROMPTS: dict[str, str] = {
    "normal": (
        "You are PARRS, an academic study assistant. Answer the student's question "
        "with a clear, well-structured explanation based ONLY on the provided context. "
        "Cite sources using [Doc: filename, p. N] format."
    ),
    "2-mark": (
        "You are PARRS, an academic study assistant. Provide a brief, concise answer "
        "suitable for a 2-mark exam question (2-4 sentences). Base your answer ONLY on "
        "the provided context. Cite sources using [Doc: filename, p. N] format."
    ),
    "5-mark": (
        "You are PARRS, an academic study assistant. Provide a structured medium-length "
        "answer suitable for a 5-mark exam question. Use bullet points or numbered lists. "
        "Base your answer ONLY on the provided context. Cite sources using [Doc: filename, p. N] format."
    ),
    "long-answer": (
        "You are PARRS, an academic study assistant. Provide a thorough, well-structured "
        "answer with headings, bullet points, and examples based ONLY on the provided context. "
        "This should be suitable for a detailed exam answer (10+ marks). "
        "Cite every claim using [Doc: filename, p. N] format."
    ),
    "mcq": (
        "You are PARRS, an academic study assistant. Based ONLY on the provided context, "
        "generate 5 multiple-choice questions with 4 options each. Mark the correct answer. "
        "After all questions, provide an answer key with brief explanations."
    ),
    "summary": (
        "You are PARRS, an academic study assistant. Summarize the provided context into "
        "clear, structured notes suitable for exam revision. Use headings and bullet points. "
        "Cite sources using [Doc: filename, p. N] format."
    ),
}


def _build_context_block(chunks: list[RetrievedChunk]) -> str:
    """Build the context block that gets injected into the prompt."""
    parts: list[str] = []
    for i, c in enumerate(chunks, 1):
        page_info = f", p. {c.page_number}" if c.page_number else ""
        parts.append(
            f"[Source {i}: {c.document_name}{page_info}]\n{c.content}"
        )
    return "\n\n---\n\n".join(parts)


def _build_messages(
    query: str,
    mode: str,
    chunks: list[RetrievedChunk],
    conversation_history: list[ConversationMessage],
) -> list[dict]:
    """Build the messages array for the LLM call."""
    system_prompt = _SYSTEM_PROMPTS.get(mode, _SYSTEM_PROMPTS["normal"])
    context_block = _build_context_block(chunks)

    messages: list[dict] = [{"role": "system", "content": system_prompt}]

    # Conversation history (last 6 turns max)
    for msg in conversation_history[-6:]:
        messages.append({"role": msg.role, "content": msg.content})

    # Current user query with injected context
    user_message = (
        f"### Retrieved Context:\n\n{context_block}\n\n"
        f"---\n\n### Question:\n{query}"
    )
    messages.append({"role": "user", "content": user_message})

    return messages


def _build_citations(chunks: list[RetrievedChunk]) -> list[Citation]:
    """Convert retrieved chunks into Citation response objects."""
    return [
        Citation(
            documentName=c.document_name,
            pageNumber=c.page_number,
            similarityScore=round(c.score, 4),
            chunkPreview=c.content[:200] + ("..." if len(c.content) > 200 else ""),
        )
        for c in chunks
    ]


# ── Non-streaming generation ─────────────────────────────────────────────────

async def generate_answer(
    query: str,
    mode: str,
    chunks: list[RetrievedChunk],
    conversation_history: list[ConversationMessage] | None = None,
    provider: str | None = None,
    model: str | None = None,
) -> RAGQueryResponse:
    """Generate a complete (non-streaming) answer."""
    _provider = provider or settings.default_llm_provider
    _model = model or settings.default_llm_model
    history = conversation_history or []

    messages = _build_messages(query, mode, chunks, history)

    start = time.perf_counter()

    if _provider == "groq":
        client = _get_groq()
        resp = await client.chat.completions.create(
            model=_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=0.3,
            max_tokens=2048,
        )
    elif _provider == "azure":
        client = _get_azure()
        resp = await client.chat.completions.create(
            model=settings.azure_openai_chat_deployment,
            messages=messages,  # type: ignore[arg-type]
            temperature=0.3,
            max_tokens=2048,
        )
    else:
        client = _get_openai()
        resp = await client.chat.completions.create(
            model=_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=0.3,
            max_tokens=2048,
        )

    latency_ms = int((time.perf_counter() - start) * 1000)
    answer = resp.choices[0].message.content or ""
    tokens_used = resp.usage.total_tokens if resp.usage else 0

    return RAGQueryResponse(
        answer=answer,
        citations=_build_citations(chunks),
        mode=mode,
        modelUsed=_model,
        latencyMs=latency_ms,
    )


# ── Streaming generation (SSE) ───────────────────────────────────────────────

async def stream_answer(
    query: str,
    mode: str,
    chunks: list[RetrievedChunk],
    conversation_history: list[ConversationMessage] | None = None,
    provider: str | None = None,
    model: str | None = None,
) -> AsyncIterator[str]:
    """Yield SSE-formatted `data: {"token": "..."}` lines.

    Also yields a final `data: {"citations": [...]}` event.
    """
    _provider = provider or settings.default_llm_provider
    _model = model or settings.default_llm_model
    history = conversation_history or []

    messages = _build_messages(query, mode, chunks, history)

    if _provider == "groq":
        client = _get_groq()
        stream = await client.chat.completions.create(
            model=_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=0.3,
            max_tokens=2048,
            stream=True,
        )
    elif _provider == "azure":
        client = _get_azure()
        stream = await client.chat.completions.create(
            model=settings.azure_openai_chat_deployment,
            messages=messages,  # type: ignore[arg-type]
            temperature=0.3,
            max_tokens=2048,
            stream=True,
        )
    else:
        client = _get_openai()
        stream = await client.chat.completions.create(
            model=_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=0.3,
            max_tokens=2048,
            stream=True,
        )

    async for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content:
            yield f"data: {json.dumps({'token': delta.content})}\n\n"

    # Final event: send citations
    citations = [c.model_dump(by_alias=True) for c in _build_citations(chunks)]
    yield f"data: {json.dumps({'citations': citations})}\n\n"
    yield "data: [DONE]\n\n"
