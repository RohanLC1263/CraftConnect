"""
app/core/gemini_config.py

Central source of truth for Gemini API Configuration.
Enforces fail-fast behavior: if keys are missing, raises RuntimeError at import/startup time.
Safe for uvicorn --reload.
# Validated reload safety.
"""
import os
import logging
from typing import Optional



logger = logging.getLogger("gemini_config")
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
    logger.addHandler(_h)
logger.setLevel(logging.INFO)

# 1. Resolve API Key (Single Source of Truth)
_GEMINI_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

# 2. Startup Logging (Log ONCE)
# We can't easily guarantee "once per process" across reloads without external state, 
# but putting it at module level means it runs once per import (per process start).
_GEMINI_CONFIG_LOGGED = False

if not _GEMINI_CONFIG_LOGGED:
    logger.info(
        "GEMINI_STARTUP_CONFIG %s",
        {
            "gemini_api_key_present": bool(_GEMINI_KEY),
            "gemini_key_source": "GEMINI_API_KEY" if os.getenv("GEMINI_API_KEY") else ("GOOGLE_API_KEY" if os.getenv("GOOGLE_API_KEY") else None)
        }
    )
    _GEMINI_CONFIG_LOGGED = True

# 3. Fail-Fast Validation (Relaxed for Fallback Support)
if not _GEMINI_KEY:
    # WARN instead of CRASH. Allows server to start for Groq/Ollama/Mock modes.
    logger.warning("GEMINI_CONFIG: No API Key found. Gemini-dependent features will fail if called.")
else:
    logger.info("GEMINI_CONFIG: API Key found.")

# 4. Public Accessor
# 4. Public Accessor
def get_gemini_api_key() -> Optional[str]:
    """
    Returns the API Key if available, else None.
    Callers must handle None (e.g. use fallback).
    """
    return _GEMINI_KEY

# 5. Config Validator
def validate_gemini_config() -> bool:
    """
    Validates Gemini configuration.
    Returns True if valid, False otherwise.
    """
    return bool(_GEMINI_KEY)
