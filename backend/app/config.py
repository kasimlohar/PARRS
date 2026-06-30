"""Application settings loaded from environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration — reads from .env / environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── App ───────────────────────────────────────────────────────────────
    app_name: str = "PARRS"
    debug: bool = False
    allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
    ]

    # ── Supabase ──────────────────────────────────────────────────────────
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    supabase_jwt_secret: str

    # ── Gemini ────────────────────────────────────────────────────────────
    gemini_api_key: str = ""
    default_llm_provider: str = "gemini"  # "gemini" | "groq"
    default_llm_model: str = "gemini-2.5-flash"

    # ── Groq (fallback) ───────────────────────────────────────────────────
    groq_api_key: str = ""

    # ── Embeddings ────────────────────────────────────────────────────────
    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768

    # ── RAG Tuning ────────────────────────────────────────────────────────
    chunk_size: int = 512          # tokens
    chunk_overlap: int = 50        # tokens
    retrieval_top_k: int = 10
    rerank_top_n: int = 5
    similarity_threshold: float = 0.65
    hybrid_vector_weight: float = 0.7
    hybrid_bm25_weight: float = 0.3
    rrf_k: int = 60               # RRF smoothing constant (standard = 60)
    context_expansion_window: int = 1  # adjacent chunks to fetch (0 = disabled)

    # ── Reranker ──────────────────────────────────────────────────────────
    reranker_enabled: bool = True
    reranker_model: str = "ms-marco-MiniLM-L-12-v2"  # cross-encoder model
    reranker_max_length: int = 512   # max token length for reranker input

    # ── Limits ────────────────────────────────────────────────────────────
    max_file_size_mb: int = 50
    max_documents_per_subject: int = 50
    rate_limit_per_minute: int = 60

    # ── Cache ─────────────────────────────────────────────────────────────
    cache_enabled: bool = True
    cache_backend: str = "redis"            # "redis" | "memory"
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_embeddings: int = 3600        # 1 hour (deterministic, per PRD)
    cache_ttl_retrieval: int = 120          # 2 min — accounts for new uploads
    cache_ttl_generation: int = 300         # 5 min — LLM answers
    cache_max_memory_entries: int = 10000   # for in-memory LRU fallback


settings = Settings()  # type: ignore[call-arg]
