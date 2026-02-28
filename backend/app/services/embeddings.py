"""Embedding service — uses Google Gemini gemini-embedding-001 with rate-limit handling."""

from __future__ import annotations

import asyncio
import logging
import random
from typing import Optional

from google import genai
from google.genai import types
from google.genai.errors import ClientError

from app.config import settings

logger = logging.getLogger(__name__)

_gemini_client: Optional[genai.Client] = None

# Gemini free tier: 15 RPM for embedding models → keep batches small + delay
_BATCH_SIZE = 20          # texts per API call (well within per-request limits)
_DELAY_BETWEEN_BATCHES = 4.5  # seconds between batches (~13 RPM, safe under 15 RPM)
_MAX_RETRIES = 5          # retries per batch on 429
_BASE_BACKOFF = 10.0      # initial backoff seconds on 429


def _get_client() -> genai.Client:
    global _gemini_client
    if _gemini_client is None:
        _gemini_client = genai.Client(api_key=settings.gemini_api_key)
        logger.info("Embedding client: Google Gemini (%s)", settings.embedding_model)
    return _gemini_client


async def _embed_batch_with_retry(
    client: genai.Client,
    model: str,
    texts: list[str],
    dims: int,
) -> list[list[float]]:
    """Embed a single batch with exponential backoff on 429 errors."""
    for attempt in range(_MAX_RETRIES):
        try:
            resp = await asyncio.to_thread(
                client.models.embed_content,
                model=model,
                contents=texts,
                config=types.EmbedContentConfig(
                    output_dimensionality=dims,
                ),
            )
            return [list(emb.values) for emb in resp.embeddings]
        except ClientError as exc:
            if exc.code == 429:
                backoff = _BASE_BACKOFF * (2 ** attempt) + random.uniform(0, 2)
                logger.warning(
                    "Gemini embedding 429 (attempt %d/%d), retrying in %.1fs",
                    attempt + 1, _MAX_RETRIES, backoff,
                )
                await asyncio.sleep(backoff)
            else:
                raise
    # Final attempt — let it raise naturally
    resp = await asyncio.to_thread(
        client.models.embed_content,
        model=model,
        contents=texts,
        config=types.EmbedContentConfig(output_dimensionality=dims),
    )
    return [list(emb.values) for emb in resp.embeddings]


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a batch of texts.

    Handles Gemini free-tier rate limits with small batches, delays,
    and exponential backoff on 429 errors.
    """
    if not texts:
        return []

    client = _get_client()
    model = settings.embedding_model
    dims = settings.embedding_dimensions
    all_embeddings: list[list[float]] = []
    total_batches = (len(texts) + _BATCH_SIZE - 1) // _BATCH_SIZE

    for batch_num, i in enumerate(range(0, len(texts), _BATCH_SIZE)):
        batch = texts[i : i + _BATCH_SIZE]

        if batch_num > 0:
            # Pace requests to stay under 15 RPM
            await asyncio.sleep(_DELAY_BETWEEN_BATCHES)

        logger.info("Embedding batch %d/%d (%d texts)", batch_num + 1, total_batches, len(batch))
        embeddings = await _embed_batch_with_retry(client, model, batch, dims)
        all_embeddings.extend(embeddings)

    return all_embeddings


async def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    vectors = await embed_texts([text])
    return vectors[0]
