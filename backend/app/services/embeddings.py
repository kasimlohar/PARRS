"""Embedding service — currently supports OpenAI text-embedding-3-small."""

from __future__ import annotations

import logging
from typing import Optional

from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)

_openai_client: Optional[AsyncOpenAI] = None


def _get_openai() -> AsyncOpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _openai_client


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a batch of texts.

    Returns a list of embedding vectors (each of length `embedding_dimensions`).
    """
    if not texts:
        return []

    client = _get_openai()

    # OpenAI allows up to 2048 inputs per call; batch if needed
    batch_size = 512
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        resp = await client.embeddings.create(
            input=batch,
            model=settings.openai_embedding_model,
            dimensions=settings.embedding_dimensions,
        )
        for item in resp.data:
            all_embeddings.append(item.embedding)

    return all_embeddings


async def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    vectors = await embed_texts([text])
    return vectors[0]
