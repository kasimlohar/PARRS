-- ============================================================================
-- Migration 007: Enhance query_logs for analytics
-- ============================================================================

-- Add extra columns to query_logs for richer analytics
alter table public.query_logs
    add column if not exists chunk_count   int default 0,
    add column if not exists provider      varchar(20),
    add column if not exists model_used    varchar(50);

-- ── Analytics RPCs ───────────────────────────────────────────────────────────

-- Daily query counts for the last N days (for chart)
create or replace function public.daily_query_counts(
    p_user_id  uuid,
    p_days     int default 14
)
returns table (day date, query_count bigint)
language sql stable security definer
as $$
    select
        d::date as day,
        count(ql.id) as query_count
    from generate_series(
        (current_date - (p_days - 1)),
        current_date,
        '1 day'::interval
    ) as d
    left join public.query_logs ql
        on ql.user_id = p_user_id
        and ql.created_at::date = d::date
    group by d::date
    order by d::date;
$$;

-- Mode distribution (count per mode)
create or replace function public.mode_distribution(
    p_user_id uuid
)
returns table (mode varchar, query_count bigint)
language sql stable security definer
as $$
    select
        ql.mode,
        count(*) as query_count
    from public.query_logs ql
    where ql.user_id = p_user_id
    group by ql.mode
    order by query_count desc;
$$;

-- Top subjects by query count
create or replace function public.top_subjects_by_queries(
    p_user_id uuid,
    p_limit   int default 5
)
returns table (subject_id uuid, subject_name text, query_count bigint)
language sql stable security definer
as $$
    select
        s.id as subject_id,
        s.name as subject_name,
        count(ql.id) as query_count
    from public.subjects s
    left join public.query_logs ql
        on ql.subject_id = s.id
        and ql.user_id = p_user_id
    where s.user_id = p_user_id
    group by s.id, s.name
    order by query_count desc
    limit p_limit;
$$;

-- Aggregate stats (total queries, avg latency, this-week count)
create or replace function public.query_aggregate_stats(
    p_user_id uuid
)
returns table (
    total_queries    bigint,
    avg_latency_ms   numeric,
    queries_this_week bigint
)
language sql stable security definer
as $$
    select
        count(*) as total_queries,
        coalesce(round(avg(latency_ms), 0), 0) as avg_latency_ms,
        count(*) filter (
            where created_at >= date_trunc('week', current_date)
        ) as queries_this_week
    from public.query_logs
    where user_id = p_user_id;
$$;
