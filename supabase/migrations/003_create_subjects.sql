-- ============================================================================
-- Migration 003: Subjects table
-- ============================================================================

create table if not exists public.subjects (
    id              uuid primary key default uuid_generate_v4(),
    user_id         uuid not null references public.users(id) on delete cascade,
    name            varchar(255) not null,
    semester        smallint not null check (semester between 1 and 8),
    document_count  int not null default 0,
    created_at      timestamptz not null default now(),
    updated_at      timestamptz not null default now()
);

create index idx_subjects_user_semester on public.subjects (user_id, semester);

alter table public.subjects enable row level security;

create policy "Users can manage own subjects"
    on public.subjects for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);
