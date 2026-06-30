"""
Supabase client singletons.

- `supabase_admin`  → uses service_role_key (bypasses RLS, for server-side ops)
- `get_supabase_client(access_token)` → per-request client scoped to user
"""

from functools import lru_cache

from supabase import create_client, Client

from app.config import settings


@lru_cache(maxsize=1)
def get_supabase_admin() -> Client:
    """Return a service-role Supabase client (bypasses RLS)."""
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


def get_supabase_client(access_token: str) -> Client:
    """Return a Supabase client scoped to the authenticated user's JWT."""
    client = create_client(settings.supabase_url, settings.supabase_anon_key)
    client.auth.set_session(access_token, "")  # type: ignore[arg-type]
    client.postgrest.auth(access_token)
    return client
