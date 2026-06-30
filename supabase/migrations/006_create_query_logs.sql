-- ============================================================================
-- Migration 006: Query logs & generated outputs
-- ============================================================================

create table if not exists public.query_logs (
    id                  uuid primary key default uuid_generate_v4(),
    user_id             uuid not null references public.users(id) on delete cascade,
    subject_id          uuid references public.subjects(id) on delete set null,
    query_text          text not null,
    mode                varchar(20) not null,
    retrieved_chunk_ids uuid[],
    latency_ms          int,
    created_at          timestamptz not null default now()
);

create index idx_query_logs_user on public.query_logs (user_id, created_at desc);

alter table public.query_logs enable row level security;

create policy "Users can manage own query logs"
    on public.query_logs for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);


create table if not exists public.generated_outputs (
    id              uuid primary key default uuid_generate_v4(),
    query_log_id    uuid not null references public.query_logs(id) on delete cascade,
    user_id         uuid not null references public.users(id) on delete cascade,
    content         text not null,
    citations       jsonb not null default '[]',
    model_used      varchar(50),
    tokens_used     int,
    grounded        boolean,
    created_at      timestamptz not null default now()
);

create index idx_generated_outputs_query on public.generated_outputs (query_log_id);

alter table public.generated_outputs enable row level security;

create policy "Users can manage own generated outputs"
    on public.generated_outputs for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);
