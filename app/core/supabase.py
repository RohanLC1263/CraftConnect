import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

try:
    from supabase import create_client, Client
except ImportError:  # pragma: no cover - depends on environment
    create_client = None  # type: ignore[assignment]
    Client = Any  # type: ignore[misc,assignment]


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


class _UnavailableSupabaseClient:
    def __init__(self, reason: str):
        self._reason = reason

    def __getattr__(self, _name: str):
        raise RuntimeError(self._reason)


url = _normalize_supabase_url(url)

if create_client is None:
    supabase = _UnavailableSupabaseClient(
        "supabase package is not installed. Install dependencies from requirements.txt"
    )
elif not url or not key:
    supabase = _UnavailableSupabaseClient(
        "SUPABASE_URL/SUPABASE_KEY are not configured. Set environment variables before starting backend."
    )
else:
    try:
        supabase: Client = create_client(url, key)
    except Exception as e:  # pragma: no cover - external client init
        logger.exception("Failed to initialize Supabase client")
        supabase = _UnavailableSupabaseClient(f"Supabase client init failed: {e}")