"""Embedding service — supports Azure OpenAI and OpenAI direct."""

from __future__ import annotations

import logging
from typing import Optional, Union

from openai import AsyncAzureOpenAI, AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)

_embedding_client: Optional[Union[AsyncAzureOpenAI, AsyncOpenAI]] = None


def _get_embedding_client() -> Union[AsyncAzureOpenAI, AsyncOpenAI]:
    global _embedding_client
    if _embedding_client is None:
        if settings.embedding_provider == "azure":
            _embedding_client = AsyncAzureOpenAI(
                api_key=settings.azure_openai_api_key,
                api_version=settings.azure_openai_api_version,
                azure_endpoint=settings.azure_openai_endpoint,
            )
            logger.info("Embedding client: Azure OpenAI (%s)", settings.azure_openai_embedding_deployment)
        else:
            _embedding_client = AsyncOpenAI(api_key=settings.openai_api_key)
            logger.info("Embedding client: OpenAI direct")
    return _embedding_client


def _get_embedding_model() -> str:
    """Return the model/deployment name based on provider."""
    if settings.embedding_provider == "azure":
        return settings.azure_openai_embedding_deployment
    return "text-embedding-3-small"


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a batch of texts.

    Returns a list of embedding vectors (each of length `embedding_dimensions`).
    """
    if not texts:
        return []

    client = _get_embedding_client()
    model = _get_embedding_model()

    # OpenAI / Azure allows up to 2048 inputs per call; batch if needed
    batch_size = 512
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        resp = await client.embeddings.create(
            input=batch,
            model=model,
            dimensions=settings.embedding_dimensions,
        )
        for item in resp.data:
            all_embeddings.append(item.embedding)

    return all_embeddings


async def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    vectors = await embed_texts([text])
    return vectors[0]
