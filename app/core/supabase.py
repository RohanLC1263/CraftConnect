
import os
from supabase import create_client, Client

url: str = os.environ.get("SUPABASE_URL", "")
key: str = os.environ.get("SUPABASE_KEY", "")

def _normalize_supabase_url(raw: str) -> str:
    """
    SUPABASE_URL should be the *project* URL, e.g. https://xxxx.supabase.co

    A common misconfiguration is to set it to a storage endpoint like:
      https://xxxx.supabase.co/storage/v1
    which breaks some client behaviors and triggers warnings.
    """
    value = (raw or "").strip()
    if not value:
        return value

    # If someone accidentally provided the storage endpoint, strip it.
    if "/storage/v1" in value:
        value = value.split("/storage/v1", 1)[0]

    # supabase-py expects the base URL without a trailing slash.
    return value.rstrip("/")

url = _normalize_supabase_url(url)

# Client for service_role usage (if needed) or general access
# For now, we use public anon key for basic ops, but we might need service_role for admin tasks
# The user environment variable should probably be SUPABASE_SERVICE_ROLE_KEY if we want to bypass RLS in orchestrator?
# The Requirement says "Backend orchestrates agents... writes agent results".
# The backend likely needs a SERVICE_ROLE key to write results if the user is not present in context?
# But here we are processing a request FROM a user, so we can use RLS with the user's token (forwarding it).
# However, for simplicity, we often use service_role in backend agents.
# Let's stick to standard key for now, warn if missing.

if not url or not key:
    # Don't crash on import, but warn. main.py startup check will enforce.
    pass

supabase: Client = create_client(url, key)
