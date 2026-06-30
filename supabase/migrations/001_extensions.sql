-- ============================================================================
-- Migration 001: Enable required extensions
-- ============================================================================

create extension if not exists "vector";      -- pgvector for embeddings
create extension if not exists "uuid-ossp";   -- uuid_generate_v4()
