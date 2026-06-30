-- ============================================================================
-- Migration 005: Chunks table (with pgvector embedding column)
-- ============================================================================

create table if not exists public.chunks (
    id              uuid primary key default uuid_generate_v4(),
    document_id     uuid not null references public.documents(id) on delete cascade,
    user_id         uuid not null references public.users(id) on delete cascade,
    subject_id      uuid not null references public.subjects(id) on delete cascade,
    content         text not null,
    embedding       vector(768) not null,
    chunk_index     int not null,
    page_number     int,
    token_count     int,
    metadata        jsonb not null default '{}',
    created_at      timestamptz not null default now()
);

-- Vector similarity index (IVFFlat for initial scale; switch to HNSW at >500K)
create index idx_chunks_embedding on public.chunks
    using ivfflat (embedding vector_cosine_ops) with (lists = 100);

-- Filtered retrieval by user + subject
create index idx_chunks_user_subject on public.chunks (user_id, subject_id);

-- Full-text search index for BM25 hybrid retrieval
create index idx_chunks_fts on public.chunks
    using gin (to_tsvector('english', content));

-- Lookup by document (for cascade counting)
create index idx_chunks_document on public.chunks (document_id);

alter table public.chunks enable row level security;

create policy "Users can manage own chunks"
    on public.chunks for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);
