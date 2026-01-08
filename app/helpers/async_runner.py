# app/helpers/async_runner.py
"""
Safe coroutine runner.

Runs an async coroutine in a fresh event loop inside a background thread.
This is useful for calling asyncio coroutines from synchronous contexts
(e.g., Streamlit callbacks) without interfering with Streamlit's event loop.

When a coroutine raises, this function re-raises a RuntimeError in the caller
thread while preserving the original exception as __cause__ for full traceability.
"""
import asyncio
import threading
from typing import Any, Coroutine

def run_coroutine_in_new_loop(coro: Coroutine[Any, Any, Any]) -> Any:
    """
    Run an async coroutine in a fresh event loop inside a background thread.
    Returns the coroutine result (blocking). Reraises exceptions from the coroutine,
    wrapping them with contextual information while preserving the original exception as the cause.

    Example:
        result = run_coroutine_in_new_loop(some_async_func(...))
    """
    result: dict = {}
    exc: dict = {}

    def _target():
        loop = None
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            res = loop.run_until_complete(coro)
            result["value"] = res
        except Exception as e:
            exc["error"] = e
        finally:
            if loop is not None:
                try:
                    loop.close()
                except Exception:
                    pass

    t = threading.Thread(target=_target, daemon=True)
    t.start()
    t.join()
    if "error" in exc:
        original = exc["error"]
        # Raise a contextual exception preserving original as __cause__
        raise RuntimeError(f"run_coroutine_in_new_loop: coroutine raised {type(original).__name__}: {original}") from original
    return result.get("value")
