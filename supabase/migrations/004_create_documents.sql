-- ============================================================================
-- Migration 004: Documents table
-- ============================================================================

create table if not exists public.documents (
    id              uuid primary key default uuid_generate_v4(),
    user_id         uuid not null references public.users(id) on delete cascade,
    subject_id      uuid not null references public.subjects(id) on delete cascade,
    name            varchar(500) not null,
    file_path       text not null,
    file_hash       char(64) not null,
    size_bytes      bigint not null,
    page_count      int,
    chunks_indexed  int not null default 0,
    status          varchar(20) not null default 'processing'
                        check (status in ('processing', 'indexed', 'failed')),
    error_message   text,
    uploaded_at     timestamptz not null default now()
);

create index idx_documents_user_subject on public.documents (user_id, subject_id);
create unique index idx_documents_user_hash on public.documents (user_id, file_hash);

alter table public.documents enable row level security;

create policy "Users can manage own documents"
    on public.documents for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- Trigger: increment / decrement subjects.document_count
create or replace function public.update_subject_doc_count()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
    if tg_op = 'INSERT' then
        update public.subjects set document_count = document_count + 1, updated_at = now()
        where id = new.subject_id;
        return new;
    elsif tg_op = 'DELETE' then
        update public.subjects set document_count = document_count - 1, updated_at = now()
        where id = old.subject_id;
        return old;
    end if;
    return null;
end;
$$;

drop trigger if exists trg_doc_count on public.documents;
create trigger trg_doc_count
    after insert or delete on public.documents
    for each row
    execute function public.update_subject_doc_count();
