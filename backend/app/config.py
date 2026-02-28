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

    # ── LLM ───────────────────────────────────────────────────────────────
    groq_api_key: str = ""
    openai_api_key: str = ""
    default_llm_provider: str = "groq"  # "groq" | "openai" | "azure"
    default_llm_model: str = "llama-3.3-70b-versatile"

    # ── Azure OpenAI ──────────────────────────────────────────────────────
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_api_version: str = "2025-01-01-preview"
    azure_openai_chat_deployment: str = "gpt-4o"
    azure_openai_embedding_deployment: str = "text-embedding-3-small"

    # ── Embeddings ────────────────────────────────────────────────────────
    embedding_provider: str = "azure"  # "openai" | "azure" | "local"
    embedding_dimensions: int = 1536

    # ── RAG Tuning ────────────────────────────────────────────────────────
    chunk_size: int = 512          # tokens
    chunk_overlap: int = 50        # tokens
    retrieval_top_k: int = 10
    rerank_top_n: int = 5
    similarity_threshold: float = 0.65
    hybrid_vector_weight: float = 0.7
    hybrid_bm25_weight: float = 0.3

    # ── Limits ────────────────────────────────────────────────────────────
    max_file_size_mb: int = 50
    max_documents_per_subject: int = 50
    rate_limit_per_minute: int = 60


settings = Settings()  # type: ignore[call-arg]
