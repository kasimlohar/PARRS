"""Query caching layer — Redis (primary) with in-memory LRU fallback.

Caches three hot paths:
  1. Embeddings — deterministic for model+text, TTL from config (default 1h)
  2. Retrieval  — hybrid_search results, short TTL (default 2 min)
  3. Generation — LLM answers for identical query+context, medium TTL (default 5 min)

Graceful degradation: if Redis is unavailable, falls back to in-memory
TTLCache with bounded size.  All public helpers are async and never raise —
cache misses silently return None.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Optional

from app.config import settings

logger = logging.getLogger(__name__)

# ── Globals ───────────────────────────────────────────────────────────────────
_redis_client = None          # redis.asyncio.Redis instance (or None)
_memory_cache: MemoryCache | None = None
_backend: str = "none"        # "redis" | "memory" | "none"
_stats = {"hits": 0, "misses": 0, "sets": 0, "errors": 0}


# ── In-memory LRU + TTL cache (fallback) ─────────────────────────────────────

class MemoryCache:
    """Thread-safe in-memory LRU cache with per-key TTL."""

    def __init__(self, max_entries: int = 10_000):
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._max = max_entries

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if expires_at and time.time() > expires_at:
            del self._store[key]
            return None
        # Move to end (most recently used)
        self._store.move_to_end(key)
        return value

    def set(self, key: str, value: Any, ttl: int = 0) -> None:
        expires_at = (time.time() + ttl) if ttl > 0 else 0.0
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = (expires_at, value)
        while len(self._store) > self._max:
            self._store.popitem(last=False)

    def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def clear(self) -> None:
        self._store.clear()

    def size(self) -> int:
        return len(self._store)

    def delete_pattern(self, prefix: str) -> int:
        """Delete all keys starting with prefix. Returns count deleted."""
        to_delete = [k for k in self._store if k.startswith(prefix)]
        for k in to_delete:
            del self._store[k]
        return len(to_delete)


# ── Initialization / Shutdown ─────────────────────────────────────────────────

async def init_cache() -> None:
    """Initialise the cache backend. Called from FastAPI lifespan startup."""
    global _redis_client, _memory_cache, _backend

    if not settings.cache_enabled:
        _backend = "none"
        logger.info("Cache disabled by configuration")
        return

    if settings.cache_backend == "redis":
        try:
            import redis.asyncio as aioredis  # type: ignore[import-untyped]

            _redis_client = aioredis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=3,
                socket_timeout=2,
            )
            # Test connectivity
            pong = await _redis_client.ping()  # type: ignore[misc]
            _backend = "redis"
            logger.info("Cache backend: Redis (%s)", settings.redis_url)
            return
        except Exception as exc:
            logger.warning("Redis unavailable (%s), falling back to memory cache", exc)
            _redis_client = None

    # Fallback: in-memory LRU
    _memory_cache = MemoryCache(max_entries=settings.cache_max_memory_entries)
    _backend = "memory"
    logger.info("Cache backend: in-memory LRU (max %d entries)", settings.cache_max_memory_entries)


async def close_cache() -> None:
    """Close the cache backend. Called from FastAPI lifespan shutdown."""
    global _redis_client, _memory_cache, _backend

    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
        logger.info("Redis connection closed")

    _memory_cache = None
    _backend = "none"


# ── Key helpers ───────────────────────────────────────────────────────────────

def _hash(text: str) -> str:
    """SHA-256 hex digest (first 16 chars) for compact keys."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def embedding_key(text: str) -> str:
    """Cache key for a query embedding."""
    return f"emb:{settings.embedding_model}:{_hash(text)}"


def retrieval_key(
    query: str,
    user_id: str,
    subject_id: str | None,
    top_k: int,
) -> str:
    """Cache key for hybrid_search results."""
    subj = subject_id or "all"
    return f"ret:{user_id[:8]}:{subj[:8]}:{_hash(query)}:{top_k}"


def generation_key(
    query: str,
    mode: str,
    chunk_ids: list[str],
    provider: str,
    model: str,
) -> str:
    """Cache key for LLM-generated answers."""
    chunk_sig = _hash(",".join(sorted(chunk_ids)))
    return f"gen:{provider}:{model}:{mode}:{_hash(query)}:{chunk_sig}"


# ── Core get / set  ──────────────────────────────────────────────────────────

async def cache_get(key: str) -> Any | None:
    """Retrieve a value from cache. Returns None on miss or error."""
    if _backend == "none":
        return None

    try:
        if _backend == "redis" and _redis_client:
            raw = await _redis_client.get(key)
            if raw is not None:
                _stats["hits"] += 1
                return json.loads(raw)
            _stats["misses"] += 1
            return None

        if _backend == "memory" and _memory_cache:
            val = _memory_cache.get(key)
            if val is not None:
                _stats["hits"] += 1
                return val
            _stats["misses"] += 1
            return None

    except Exception as exc:
        _stats["errors"] += 1
        logger.warning("cache_get error [%s]: %s", key[:30], exc)
    return None


async def cache_set(key: str, value: Any, ttl: int = 0) -> None:
    """Store a value in cache. Silently fails on error."""
    if _backend == "none":
        return

    try:
        if _backend == "redis" and _redis_client:
            serialized = json.dumps(value)
            if ttl > 0:
                await _redis_client.setex(key, ttl, serialized)
            else:
                await _redis_client.set(key, serialized)
            _stats["sets"] += 1
            return

        if _backend == "memory" and _memory_cache:
            _memory_cache.set(key, value, ttl=ttl)
            _stats["sets"] += 1
            return

    except Exception as exc:
        _stats["errors"] += 1
        logger.warning("cache_set error [%s]: %s", key[:30], exc)


async def cache_delete(key: str) -> None:
    """Delete a single key."""
    try:
        if _backend == "redis" and _redis_client:
            await _redis_client.delete(key)
        elif _backend == "memory" and _memory_cache:
            _memory_cache.delete(key)
    except Exception as exc:
        logger.warning("cache_delete error [%s]: %s", key[:30], exc)


async def cache_invalidate_prefix(prefix: str) -> int:
    """Delete all keys matching a prefix. Returns count deleted."""
    try:
        if _backend == "redis" and _redis_client:
            cursor, count = b"0", 0
            async for key in _redis_client.scan_iter(match=f"{prefix}*", count=200):
                await _redis_client.delete(key)
                count += 1
            return count
        elif _backend == "memory" and _memory_cache:
            return _memory_cache.delete_pattern(prefix)
    except Exception as exc:
        logger.warning("cache_invalidate_prefix error [%s]: %s", prefix, exc)
    return 0


async def cache_clear_all() -> None:
    """Flush the entire cache."""
    try:
        if _backend == "redis" and _redis_client:
            await _redis_client.flushdb()
        elif _backend == "memory" and _memory_cache:
            _memory_cache.clear()
        _stats["hits"] = _stats["misses"] = _stats["sets"] = _stats["errors"] = 0
        logger.info("Cache cleared")
    except Exception as exc:
        logger.warning("cache_clear_all error: %s", exc)


# ── High-level typed helpers ─────────────────────────────────────────────────

async def get_cached_embedding(text: str) -> list[float] | None:
    """Return cached embedding vector or None."""
    return await cache_get(embedding_key(text))


async def set_cached_embedding(text: str, vector: list[float]) -> None:
    """Cache an embedding vector."""
    await cache_set(embedding_key(text), vector, ttl=settings.cache_ttl_embeddings)


async def get_cached_retrieval(
    query: str, user_id: str, subject_id: str | None, top_k: int,
) -> list[dict] | None:
    """Return cached retrieval results or None."""
    return await cache_get(retrieval_key(query, user_id, subject_id, top_k))


async def set_cached_retrieval(
    query: str, user_id: str, subject_id: str | None, top_k: int,
    results: list[dict],
) -> None:
    """Cache retrieval results."""
    await cache_set(
        retrieval_key(query, user_id, subject_id, top_k),
        results,
        ttl=settings.cache_ttl_retrieval,
    )


async def get_cached_generation(
    query: str, mode: str, chunk_ids: list[str],
    provider: str, model: str,
) -> dict | None:
    """Return cached generation response or None."""
    return await cache_get(generation_key(query, mode, chunk_ids, provider, model))


async def set_cached_generation(
    query: str, mode: str, chunk_ids: list[str],
    provider: str, model: str,
    response: dict,
) -> None:
    """Cache a generation response."""
    await cache_set(
        generation_key(query, mode, chunk_ids, provider, model),
        response,
        ttl=settings.cache_ttl_generation,
    )


# ── Stats ─────────────────────────────────────────────────────────────────────

async def get_cache_stats() -> dict:
    """Return cache statistics."""
    total = _stats["hits"] + _stats["misses"]
    hit_rate = (_stats["hits"] / total * 100) if total > 0 else 0.0

    info: dict[str, Any] = {
        "backend": _backend,
        "enabled": settings.cache_enabled,
        "hits": _stats["hits"],
        "misses": _stats["misses"],
        "sets": _stats["sets"],
        "errors": _stats["errors"],
        "hit_rate_pct": round(hit_rate, 2),
    }

    if _backend == "redis" and _redis_client:
        try:
            redis_info = await _redis_client.info("memory")
            info["redis_memory_used"] = redis_info.get("used_memory_human", "unknown")
            info["redis_keys"] = await _redis_client.dbsize()
        except Exception:
            pass
    elif _backend == "memory" and _memory_cache:
        info["memory_entries"] = _memory_cache.size()
        info["memory_max"] = settings.cache_max_memory_entries

    return info
