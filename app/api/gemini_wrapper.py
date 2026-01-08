"""
app/api/gemini_wrapper.py

Hardened, centralized wrapper for all Gemini API calls.
Features:
- Global concurrency control (Semaphore)
- Automatic retries with exponential backoff + jitter
- Standardized return shape
- Unified logging via gemini_observability
- Uses centralized app.core.gemini_config for fail-fast validation
"""

import os
import time
import asyncio
import random
import logging
import uuid
from typing import Optional, Dict, Any, List

# Centralized Logging
from app.api.gemini_observability import log_gemini_call
# Centralized Config
from app.core.gemini_config import get_gemini_api_key

# Configure Module-Level Logger
logger = logging.getLogger("gemini_wrapper")
logger.setLevel(logging.INFO)

# --- Configuration (Env / Defaults) ---
# API Key retrieved from centralized config (guaranteed to be present if module loaded)
try:
    API_KEY = get_gemini_api_key()
except Exception:
    # This might happen if config check failed but we are in a context catching that error
    API_KEY = None

MAX_RETRIES = int(os.getenv("GENAI_MAX_RETRIES", "3"))
RETRY_BASE_DELAY = float(os.getenv("GENAI_RETRY_BASE_DELAY", "2.0")) # seconds
MAX_CONCURRENCY = int(os.getenv("GENAI_MAX_CONCURRENCY", "2"))

# Global Concurrency Semaphore
_SEMAPHORE = asyncio.Semaphore(MAX_CONCURRENCY)

# Check SDK Availability
_GENAI_AVAILABLE = False
try:
    import google.generativeai as genai
    _GENAI_AVAILABLE = True
    if API_KEY:
        genai.configure(api_key=API_KEY)
    else:
        logger.warning("Gemini API Key missing in wrapper (unexpected). Calls will fail.")
except ImportError:
    logger.warning("google.generativeai SDK not installed. Wrapper will fail calls.")
    genai = None

# --- Standardized Return Shape ---
# {
#   "ok": bool,
#   "text": str | None,
#   "json": dict | None,
#   "error_code": str | None,
#   "error_message": str | None,
#   "model": str,
#   "elapsed_ms": int
# }

async def _execute_with_retry(
    operation: str,
    model_name: str,
    func_call, 
    *args, 
    **kwargs
) -> Dict[str, Any]:
    """
    Internal helper to execute a content generation function with retry logic.
    """
    if not _GENAI_AVAILABLE:
        return {
            "ok": False,
            "text": None,
            "error_code": "sdk_missing",
            "error_message": "google.generativeai SDK is not installed",
            "model": model_name,
            "elapsed_ms": 0
        }
        
    if not API_KEY:
         return {
            "ok": False,
            "text": None,
            "error_code": "api_key_missing",
            "error_message": "GEMINI_API_KEY is not set (startup validation failed?)",
            "model": model_name,
            "elapsed_ms": 0
        }

    start_time = time.time()
    last_error = None
    attempt = 0
    
    # Global Concurrency Limit
    async with _SEMAPHORE:
        while attempt <= MAX_RETRIES:
            attempt += 1
            try:
                # Execute the actual model call (awaitable)
                response = await func_call(*args, **kwargs)
                
                # Check for blocking or empty candidates
                text_content = None
                
                # Defensive attribute access for different SDK versions/response shapes
                if hasattr(response, "text"):
                     text_content = response.text
                elif hasattr(response, "parts") and response.parts:
                     text_content = response.parts[0].text
                else: 
                     # Fallback string representation if no structured text found
                     # But verify candicates exist first
                     if hasattr(response, "candidates") and not response.candidates:
                         raise ValueError("response_blocked_safety_or_empty")
                     text_content = str(response)

                elapsed_ms = int((time.time() - start_time) * 1000)
                
                # Successful Return
                log_gemini_call(
                    operation=operation,
                    model=model_name,
                    elapsed_ms=elapsed_ms,
                    ok=True,
                    empty=not bool((text_content or "").strip()),
                    extra={"attempt": attempt}
                )
                
                return {
                    "ok": True,
                    "text": text_content,
                    "error_code": None,
                    "error_message": None,
                    "model": model_name,
                    "elapsed_ms": elapsed_ms
                }

            except Exception as e:
                last_error = e
                err_str = str(e)
                err_type = type(e).__name__
                
                # Determine if retryable
                # Retry on: 429, 500, 503, specific network errors
                is_retryable = False
                if "429" in err_str or "ResourceExhausted" in err_type:
                    is_retryable = True
                elif "500" in err_str or "503" in err_str or "InternalServerError" in err_type or "ServiceUnavailable" in err_type:
                    is_retryable = True
                elif "deadline" in err_str.lower() or "timeout" in err_str.lower():
                    is_retryable = True
                
                # Stop immediately for Safety/Block issues (often 400 or ValueError from us above)
                if "response_blocked" in err_str or "safety" in err_str.lower():
                    is_retryable = False
                
                # Stop on API Key errors if they happen late
                if "API key" in err_str and ("invalid" in err_str or "not found" in err_str):
                    is_retryable = False

                elapsed_ms = int((time.time() - start_time) * 1000)

                if is_retryable and attempt <= MAX_RETRIES:
                    # Exponential Backoff + Jitter
                    delay = (RETRY_BASE_DELAY * (2 ** (attempt - 1))) + (random.randint(0, 500) / 1000.0)
                    logger.warning(
                        f"Gemini {operation} attempt {attempt} failed ({err_type}), retrying in {delay:.2f}s... Error: {err_str}"
                    )
                    log_gemini_call(
                        operation=operation,
                        model=model_name,
                        elapsed_ms=elapsed_ms,
                        ok=False,
                        empty=True,
                        error_type=err_type,
                        error_message=err_str,
                        extra={"retry_delay": delay, "attempt": attempt}
                    )
                    await asyncio.sleep(delay)
                    continue
                else:
                    # Final Failure
                    error_code = "unknown_gemini_error"
                    if "429" in err_str: error_code = "rate_limit_exceeded"
                    elif "blocked" in err_str: error_code = "safety_blocked"
                    elif "deadline" in err_str.lower(): error_code = "timeout"
                    
                    log_gemini_call(
                        operation=operation,
                        model=model_name,
                        elapsed_ms=elapsed_ms,
                        ok=False,
                        empty=True,
                        error_type=err_type,
                        error_message=err_str,
                        extra={"final_attempt": attempt}
                    )
                    
                    return {
                        "ok": False,
                        "text": None,
                        "error_code": error_code,
                        "error_message": err_str,
                        "model": model_name,
                        "elapsed_ms": elapsed_ms
                    }

    # Should not be reachable
    return {"ok": False, "text": None, "error_code": "unreachable", "error_message": "Unexpected logic error", "model": model_name, "elapsed_ms": 0}


# --- Public Async APIs ---

async def generate_text(
    prompt: str,
    model: str = "gemini-flash-latest",
    temperature: float = 0.7,
    max_tokens: int = 1000
) -> Dict[str, Any]:
    """
    Generate text from Gemini.
    """
    async def _call():
        m = genai.GenerativeModel(model)
        # Using async generate_content if available, else run sync in thread
        return await asyncio.to_thread(
             m.generate_content,
             prompt,
             generation_config=genai.types.GenerationConfig(
                 temperature=temperature,
                 max_output_tokens=max_tokens
             )
        )

    return await _execute_with_retry("text_generate", model, _call)


async def generate_vision(
    prompt: str,
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    model: str = "gemini-flash-latest"
) -> Dict[str, Any]:
    """
    Generate content from Image + Prompt.
    """
    async def _call():
        m = genai.GenerativeModel(model)
        contents = [
            prompt,
            {"mime_type": mime_type, "data": image_bytes}
        ]
        return await asyncio.to_thread(
            m.generate_content, 
            contents
        )

    return await _execute_with_retry("vision_generate", model, _call)
