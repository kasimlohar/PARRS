-- ============================================================================
-- Migration 007: RPC functions for vector search & hybrid search
-- ============================================================================

-- Pure vector similarity search
create or replace function public.match_chunks(
    query_embedding vector(768),
    filter_user_id uuid,
    filter_subject_id uuid default null,
    match_count int default 10,
    match_threshold float default 0.65
)
returns table (
    id uuid,
    document_id uuid,
    subject_id uuid,
    content text,
    chunk_index int,
    page_number int,
    metadata jsonb,
    similarity float
)
language plpgsql
security definer set search_path = ''
as $$
begin
    return query
        select
            c.id,
            c.document_id,
            c.subject_id,
            c.content,
            c.chunk_index,
            c.page_number,
            c.metadata,
            1 - (c.embedding <=> query_embedding) as similarity
        from public.chunks c
        where c.user_id = filter_user_id
          and (filter_subject_id is null or c.subject_id = filter_subject_id)
          and 1 - (c.embedding <=> query_embedding) >= match_threshold
        order by c.embedding <=> query_embedding
        limit match_count;
end;
$$;

-- Full-text (BM25) search
create or replace function public.bm25_search(
    query_text text,
    filter_user_id uuid,
    filter_subject_id uuid default null,
    match_count int default 10
)
returns table (
    id uuid,
    document_id uuid,
    subject_id uuid,
    content text,
    chunk_index int,
    page_number int,
    metadata jsonb,
    rank real
)
language plpgsql
security definer set search_path = ''
as $$
begin
    return query
        select
            c.id,
            c.document_id,
            c.subject_id,
            c.content,
            c.chunk_index,
            c.page_number,
            c.metadata,
            ts_rank_cd(
                to_tsvector('english', c.content),
                plainto_tsquery('english', query_text)
            ) as rank
        from public.chunks c
        where c.user_id = filter_user_id
          and (filter_subject_id is null or c.subject_id = filter_subject_id)
          and to_tsvector('english', c.content) @@ plainto_tsquery('english', query_text)
        order by rank desc
        limit match_count;
end;
$$;
