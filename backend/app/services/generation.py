"""LLM generation service — mode-aware prompt building + streaming support."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import AsyncIterator, Optional

from google import genai
from google.genai import types
from groq import AsyncGroq

from app.config import settings
from app.core.exceptions import LLMError
from app.models.chat import Citation, ConversationMessage, RAGQueryResponse
from app.services.retrieval import RetrievedChunk

logger = logging.getLogger(__name__)

# ── Clients (lazy init) ──────────────────────────────────────────────────────
_gemini_client: Optional[genai.Client] = None
_groq_client: Optional[AsyncGroq] = None


def _get_gemini() -> genai.Client:
    global _gemini_client
    if _gemini_client is None:
        _gemini_client = genai.Client(api_key=settings.gemini_api_key)
    return _gemini_client


def _get_groq() -> AsyncGroq:
    global _groq_client
    if _groq_client is None:
        _groq_client = AsyncGroq(api_key=settings.groq_api_key)
    return _groq_client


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
    if chunks:
        user_message = (
            f"### Retrieved Context:\n\n{context_block}\n\n"
            f"---\n\n### Question:\n{query}"
        )
    else:
        user_message = (
            f"### Question:\n{query}\n\n"
            "Note: No relevant context was found in the uploaded study materials. "
            "Please let the student know that no matching content was found and "
            "suggest they upload relevant documents or rephrase their question."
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

    try:
        if _provider == "gemini":
            answer = await _generate_gemini(_model, messages)
        elif _provider == "groq":
            answer = await _generate_groq(_model, messages)
        else:
            raise ValueError(f"Unsupported LLM provider: {_provider}")
    except LLMError:
        raise
    except Exception as exc:
        logger.error("LLM generation failed (%s/%s): %s", _provider, _model, exc, exc_info=True)
        raise LLMError(f"Generation failed: {exc}") from exc

    latency_ms = int((time.perf_counter() - start) * 1000)

    return RAGQueryResponse(
        answer=answer,
        citations=_build_citations(chunks),
        mode=mode,
        modelUsed=_model,
        latencyMs=latency_ms,
    )


async def _generate_gemini(model: str, messages: list[dict]) -> str:
    """Run Gemini non-streaming generation in a thread."""
    client = _get_gemini()
    system_text = messages[0]["content"] if messages and messages[0]["role"] == "system" else ""
    gemini_contents = _to_gemini_contents(messages)

    resp = await asyncio.to_thread(
        client.models.generate_content,
        model=model,
        contents=gemini_contents,
        config=types.GenerateContentConfig(
            system_instruction=system_text,
            temperature=0.3,
            max_output_tokens=2048,
        ),
    )
    return resp.text or ""


async def _generate_groq(model: str, messages: list[dict]) -> str:
    """Run Groq non-streaming generation."""
    client = _get_groq()
    resp = await client.chat.completions.create(
        model=model,
        messages=messages,  # type: ignore[arg-type]
        temperature=0.3,
        max_tokens=2048,
    )
    return resp.choices[0].message.content or ""


def _to_gemini_contents(messages: list[dict]) -> list[types.Content]:
    """Convert OpenAI-style messages (minus system) to Gemini Content objects."""
    contents = []
    for msg in messages[1:]:  # skip system
        role = "user" if msg["role"] == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])])
        )
    return contents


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

    try:
        if _provider == "gemini":
            async for sse_line in _stream_gemini(_model, messages):
                yield sse_line

        elif _provider == "groq":
            async for sse_line in _stream_groq(_model, messages):
                yield sse_line
        else:
            raise ValueError(f"Unsupported LLM provider: {_provider}")

    except LLMError:
        raise
    except Exception as exc:
        logger.error("LLM streaming failed (%s/%s): %s", _provider, _model, exc, exc_info=True)
        yield f"data: {json.dumps({'error': str(exc)})}\n\n"

    # Final event: send citations
    citations = [c.model_dump(by_alias=True) for c in _build_citations(chunks)]
    yield f"data: {json.dumps({'citations': citations})}\n\n"
    yield "data: [DONE]\n\n"


async def _stream_gemini(model: str, messages: list[dict]) -> AsyncIterator[str]:
    """Stream from Gemini, properly offloading blocking iteration to threads."""
    client = _get_gemini()
    system_text = messages[0]["content"] if messages and messages[0]["role"] == "system" else ""
    gemini_contents = _to_gemini_contents(messages)

    # Create the sync stream iterator in a thread
    def _create_stream():
        return client.models.generate_content_stream(
            model=model,
            contents=gemini_contents,
            config=types.GenerateContentConfig(
                system_instruction=system_text,
                temperature=0.3,
                max_output_tokens=2048,
            ),
        )

    stream_iter = await asyncio.to_thread(_create_stream)

    # Iterate the sync iterator by offloading each next() call to a thread
    # to avoid blocking the async event loop
    def _next_chunk(iterator):
        try:
            return next(iterator)
        except StopIteration:
            return None

    while True:
        chunk = await asyncio.to_thread(_next_chunk, stream_iter)
        if chunk is None:
            break
        if chunk.text:
            yield f"data: {json.dumps({'token': chunk.text})}\n\n"


async def _stream_groq(model: str, messages: list[dict]) -> AsyncIterator[str]:
    """Stream from Groq (native async streaming)."""
    client = _get_groq()
    stream = await client.chat.completions.create(
        model=model,
        messages=messages,  # type: ignore[arg-type]
        temperature=0.3,
        max_tokens=2048,
        stream=True,
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content:
            yield f"data: {json.dumps({'token': delta.content})}\n\n"
