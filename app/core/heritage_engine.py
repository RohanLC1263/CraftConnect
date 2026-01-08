# app/core/heritage_engine.py
"""
Heritage Engine orchestrator for CraftConnect - production-polished.

Responsibilities:
- Run the end-to-end pipeline for a single craft image:
  vision -> authenticity -> content -> pricing -> palette -> narration -> reel -> exports -> fusion suggestions
- Be resilient: optional modules degrade gracefully and partial results + error list are returned.
- Async-first, but provides a synchronous wrapper suitable for Streamlit.
- Produces well-structured result dict for UI/exports and detailed logs for debugging.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# -------------------------
# Defensive imports (optional modules)
# -------------------------
# Content generator (async class with generate_content and generate_fusion_suggestions)
try:
    from app.api.content_generator import ContentGenerator  # type: ignore
except Exception:
    ContentGenerator = None

# Pricing helper (recommend_price)
try:
    from app.helpers.pricing_helper import recommend_price  # type: ignore
except Exception:
    recommend_price = None

# Authenticity scoring helper
try:
    from app.helpers.authenticity_validator import score_authenticity  # type: ignore
except Exception:
    score_authenticity = None

# Voice synthesis: prefer text_to_speech function if exported, fallback to VoiceSynthesis adapter class
try:
    # Many adapters export both text_to_speech (async fn) and VoiceSynthesis adapter
    from app.api.voice_synthesis import text_to_speech, VoiceSynthesis  # type: ignore
except Exception:
    text_to_speech = None
    try:
        from app.api.voice_synthesis import VoiceSynthesis as VoiceSynthesisAdapter  # type: ignore
        VoiceSynthesis = VoiceSynthesisAdapter
    except Exception:
        VoiceSynthesis = None

# Reel generator
try:
    from app.helpers.reel_generator import make_reel  # type: ignore
except Exception:
    make_reel = None

# Formatting helper for platform-specific exports
try:
    from app.helpers.formatting_helper import format_for_platform  # type: ignore
except Exception:
    format_for_platform = None

# Color / palette extraction
try:
    from app.helpers.color_helper import get_dominant_colors  # type: ignore
except Exception:
    get_dominant_colors = None

# -------------------------
# Lazy singletons for optional clients
# -------------------------
_content_gen: Optional["ContentGenerator"] = None
_voice_adapter = None

if ContentGenerator is not None:
    try:
        _content_gen = ContentGenerator()
        logger.debug("ContentGenerator initialized")
    except Exception as e:
        _content_gen = None
        logger.warning("ContentGenerator instantiation failed: %s", e)

if VoiceSynthesis is not None:
    try:
        _voice_adapter = VoiceSynthesis()
        logger.debug("VoiceSynthesis adapter initialized")
    except Exception as e:
        _voice_adapter = None
        logger.warning("VoiceSynthesis adapter instantiation failed: %s", e)


# -------------------------
# Utilities
# -------------------------
def _safe_call(func: Callable, *args, default=None, **kwargs):
    """Call func safely and return default on exception while logging."""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        logger.exception("Safe call to %s failed: %s", getattr(func, "__name__", str(func)), e)
        return default


# -------------------------
# Minimal naive vision builder (fallback)
# -------------------------
def _build_naive_vision(image_path: str, craft_id: Optional[str], region: Optional[str]) -> Dict[str, Any]:
    """
    Build a minimal 'vision' dict from filename heuristics. Replace with ML vision outputs when available.
    """
    p = Path(image_path)
    stem = p.stem.replace("_", " ").replace("-", " ").title()
    tokens = stem.lower().split()
    craft_type_guess = "pottery"
    for t in ("pottery", "textile", "textiles", "weave", "wood", "jewelry", "basket", "carving", "metal"):
        if t in tokens:
            craft_type_guess = t
            break

    return {
        "craft_id": craft_id or p.stem,
        "craft_name": stem,
        "craft_type": craft_type_guess,
        "region": region or "Unknown",
        "image_path": str(p),
        "materials": [],
        "techniques": [],
        "unique_features": []
    }


# -------------------------
# Main async pipeline
# -------------------------
async def run_heritage_pipeline(
    image_path: str,
    craft_id: Optional[str] = None,
    region: Optional[str] = None,
    language: str = "en",
    reel_timeout: int = 40,
) -> Dict[str, Any]:
    """
    Execute the pipeline asynchronously.

    Returns a dict with keys:
      vision, authenticity, content, pricing, narration, reel, palette, exports, fusion_suggestions, errors

    The 'errors' list collects string markers for UI/debugging; partial outputs are still returned.
    """
    result: Dict[str, Any] = {
        "vision": None,
        "authenticity": None,
        "content": None,
        "pricing": None,
        "narration": None,
        "reel": None,
        "palette": None,
        "exports": None,
        "fusion_suggestions": None,
        "errors": [],
    }

    p = Path(image_path)
    if not p.exists():
        msg = f"image_not_found:{image_path}"
        logger.error(msg)
        result["errors"].append(msg)
        return result

    # 1) Vision
    try:
        vision = _build_naive_vision(image_path, craft_id, region)
        result["vision"] = vision
        logger.debug("Vision built: %s", vision.get("craft_name"))
    except Exception as e:
        logger.exception("Vision build failed: %s", e)
        result["vision"] = {"craft_id": craft_id or "unknown", "image_path": image_path}
        result["errors"].append(f"vision_error:{e}")

    # 2) Authenticity scoring (optional)
    try:
        if score_authenticity:
            # expect score_authenticity to accept a vision dict and return a dict
            result["authenticity"] = await _maybe_await(score_authenticity, result["vision"])
        else:
            result["authenticity"] = {"score": 50, "confidence": 0.5, "reasons": ["authenticity module unavailable"]}
    except Exception as e:
        logger.exception("Authenticity step failed: %s", e)
        result["authenticity"] = {"score": 40, "confidence": 0.3, "reasons": [str(e)]}
        result["errors"].append(f"auth_error:{e}")

    # 3) Content generation (async ContentGenerator preferred, deterministic fallback otherwise)
    try:
        if _content_gen:
            try:
                content = await _content_gen.generate_content(result["vision"], result["authenticity"])
                result["content"] = content
            except Exception as e:
                logger.exception("ContentGenerator.generate_content failed: %s", e)
                result["content"] = {"title": "", "story": "", "description": "", "hashtags": [], "seo_keywords": []}
                result["errors"].append(f"content_error:{e}")
        else:
            # deterministic fallback available in content_generator module
            try:
                from app.api.content_generator import deterministic_story, deterministic_market_description  # type: ignore
                story = deterministic_story(result["vision"])
                desc = deterministic_market_description(result["vision"], int(result["authenticity"].get("score", 50)), [])
                title = f"{result['vision'].get('craft_name','Handcrafted item')} • {result['vision'].get('region','')}"
                result["content"] = {"title": title, "story": story, "description": desc, "hashtags": ["#handmade"], "seo_keywords": []}
            except Exception as e:
                logger.exception("Deterministic content fallback failed: %s", e)
                result["content"] = {"title": "", "story": "", "description": "", "hashtags": [], "seo_keywords": []}
                result["errors"].append(f"content_fallback_error:{e}")
    except Exception as e:
        logger.exception("Content generation outer failure: %s", e)
        result["content"] = {"title": "", "story": "", "description": "", "hashtags": [], "seo_keywords": []}
        result["errors"].append(f"content_outer_error:{e}")

    # 4) Pricing intelligence (optional)
    try:
        if recommend_price:
            craft_type = (result.get("vision") or {}).get("craft_type") or "unknown"
            price_obj = await _maybe_await(recommend_price, craft_type, condition=None, apply_trend=True)
            result["pricing"] = price_obj
        else:
            result["pricing"] = {"range": (5, 50), "median": 20, "currency": "INR", "adjustments": {}, "confidence": 0.3}
    except Exception as e:
        logger.exception("Pricing step failed: %s", e)
        result["pricing"] = {"range": (5, 50), "median": 20, "currency": "INR", "adjustments": {}, "confidence": 0.2}
        result["errors"].append(f"pricing_error:{e}")

    # 5) Palette extraction (optional)
    try:
        if get_dominant_colors:
            palette = await _maybe_await(get_dominant_colors, image_path, num_colors=5)
            result["palette"] = palette or []
        else:
            result["palette"] = []
    except Exception as e:
        logger.exception("Palette extraction failed: %s", e)
        result["palette"] = []
        result["errors"].append(f"palette_error:{e}")

    # 6) Voice narration (TTS) - tolerant to function or adapter signatures
    try:
        narration_path = None
        story_text = (result.get("content") or {}).get("story") or ""
        if story_text:
            # Prefer top-level text_to_speech if available
            if text_to_speech and callable(text_to_speech):
                # attempt to call as async function; if synchronous, run in executor
                if asyncio.iscoroutinefunction(text_to_speech):
                    narration_path = await text_to_speech(story_text, craft_id or result["vision"].get("craft_id", "auto"), language)
                else:
                    loop = asyncio.get_running_loop()
                    narration_path = await loop.run_in_executor(None, lambda: text_to_speech(story_text, craft_id or result["vision"].get("craft_id", "auto"), language))
            elif _voice_adapter and hasattr(_voice_adapter, "generate_voice"):
                # try multiple possible signatures tolerant to positional/kw forms
                narration_path = await _call_voice_adapter(_voice_adapter, story_text, craft_id or result["vision"].get("craft_id", "auto"), language)
            else:
                logger.info("No TTS backend available; narration skipped.")
        result["narration"] = narration_path
    except Exception as e:
        logger.exception("Narration step failed: %s", e)
        result["narration"] = None
        result["errors"].append(f"narration_error:{e}")

    # 7) Fusion suggestions (ask content generator if available)
    try:
        if _content_gen and hasattr(_content_gen, "generate_fusion_suggestions"):
            craft_name = (result.get("vision") or {}).get("craft_name") or (result.get("vision") or {}).get("craft_type") or "handcrafted item"
            craft_type = (result.get("vision") or {}).get("craft_type", "")
            result["fusion_suggestions"] = await _content_gen.generate_fusion_suggestions(craft_name, craft_type)
        else:
            result["fusion_suggestions"] = []
    except Exception as e:
        logger.exception("Fusion suggestions failed: %s", e)
        result["fusion_suggestions"] = []
        result["errors"].append(f"fusion_error:{e}")

    # 8) Reel generation (make_reel can be blocking - run in executor and timeout)
    try:
        if make_reel and result.get("narration"):
            overlay: List[str] = []
            title = (result.get("content") or {}).get("title")
            if title:
                overlay.append(title)
            story = (result.get("content") or {}).get("story", "")
            sents = [s.strip() for s in story.split(". ") if s.strip()]
            overlay += sents[:2]
            loop = asyncio.get_running_loop()
            fut = loop.run_in_executor(None, lambda: make_reel(image_path, result.get("narration"), overlay, duration=20))
            try:
                reel_path = await asyncio.wait_for(fut, timeout=reel_timeout)
                result["reel"] = reel_path
            except asyncio.TimeoutError:
                logger.exception("Reel generation timed out for %s", image_path)
                result["reel"] = None
                result["errors"].append("reel_timeout")
        else:
            result["reel"] = None
    except Exception as e:
        logger.exception("Reel creation failed: %s", e)
        result["reel"] = None
        result["errors"].append(f"reel_error:{e}")

    # 9) Formatting exports (best-effort)
    try:
        if format_for_platform and result.get("content"):
            formatted_amazon = format_for_platform(result["content"].get("title", ""), result["content"].get("story", ""), result["content"].get("description", ""), platform="amazon")
            formatted_instagram = format_for_platform(result["content"].get("title", ""), result["content"].get("story", ""), result["content"].get("description", ""), platform="instagram")
            result["exports"] = {"amazon": formatted_amazon, "instagram": formatted_instagram}
        else:
            result["exports"] = {}
    except Exception as e:
        logger.exception("Formatting exports failed: %s", e)
        result["exports"] = {}
        result["errors"].append(f"formatting_error:{e}")

    return result


# -------------------------
# Helper: tolerant voice adapter caller
# -------------------------
async def _call_voice_adapter(adapter, text: str, craft_id: str, language: str) -> Optional[str]:
    """
    Call adapter.generate_voice tolerantly trying common signatures:
      - generate_voice(text, lang)
      - generate_voice(text=text, lang=..., craft_id=...)
      - generate_voice(text, craft_id, lang)
    Adapter may be either coroutine-based or return awaitable.
    """
    if not adapter or not hasattr(adapter, "generate_voice"):
        return None

    gen = adapter.generate_voice
    # unify the call to an awaitable
    try_order = [
        (text, language),
        (),
    ]

    # 1) try (text, lang)
    try:
        if asyncio.iscoroutinefunction(gen):
            return await gen(text, language)
        else:
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(None, lambda: gen(text, language))
    except TypeError:
        # try keyword style
        try:
            if asyncio.iscoroutinefunction(gen):
                return await gen(text=text, lang=language, craft_id=craft_id)
            else:
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, lambda: gen(text=text, lang=language, craft_id=craft_id))
        except TypeError:
            # try alternative ordering (text, craft_id, lang)
            try:
                if asyncio.iscoroutinefunction(gen):
                    return await gen(text, craft_id, language)
                else:
                    loop = asyncio.get_running_loop()
                    return await loop.run_in_executor(None, lambda: gen(text, craft_id, language))
            except Exception as e:
                logger.exception("All voice adapter invocation attempts failed: %s", e)
                return None
        except Exception as e:
            logger.exception("Voice adapter keyword invocation failed: %s", e)
            return None
    except Exception as e:
        logger.exception("Voice adapter positional invocation failed: %s", e)
        return None


# -------------------------
# Helper: allow passing sync or async functions uniformly
# -------------------------
async def _maybe_await(func_or_coro, *args, **kwargs):
    """
    If func_or_coro is awaitable (coroutinefunction or coroutine), await it.
    Otherwise call it synchronously (in threadpool if it is blocking).
    """
    try:
        if asyncio.iscoroutinefunction(func_or_coro):
            return await func_or_coro(*args, **kwargs)
        res = func_or_coro(*args, **kwargs)
        # if it returned an awaitable (coroutine) await it
        if asyncio.iscoroutine(res):
            return await res
        return res
    except Exception:
        # If sync call raised because it's blocking/IO heavy, run in executor as a last resort
        loop = asyncio.get_running_loop()
        try:
            return await loop.run_in_executor(None, lambda: func_or_coro(*args, **kwargs))
        except Exception as e:
            logger.exception("Failed to call function %s: %s", getattr(func_or_coro, "__name__", str(func_or_coro)), e)
            raise


# -------------------------
# Synchronous wrapper
# -------------------------
def run_heritage_pipeline_sync(image_path: str, craft_id: Optional[str] = None, region: Optional[str] = None, language: str = "en") -> Dict[str, Any]:
    """
    Synchronous wrapper suitable for Streamlit and other sync callers.

    Prefers app.helpers.async_runner.run_coroutine_in_new_loop if available (safe for Streamlit),
    otherwise tries to run the coroutine in the running loop or uses asyncio.run in a safe thread.
    """
    try:
        from app.helpers.async_runner import run_coroutine_in_new_loop  # type: ignore
    except Exception:
        run_coroutine_in_new_loop = None

    coro = run_heritage_pipeline(image_path, craft_id=craft_id, region=region, language=language)
    if run_coroutine_in_new_loop:
        return run_coroutine_in_new_loop(coro)

    # Try to be safe if an event loop is running (e.g., in some Streamlit runtimes)
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # run in a thread with its own loop
            import threading

            result_holder: Dict[str, Any] = {}

            def _target():
                try:
                    import asyncio as _asyncio
                    result_holder["res"] = _asyncio.run(coro)
                except Exception as e:
                    logger.exception("Background run of heritage pipeline failed: %s", e)
                    result_holder["res"] = {"errors": [f"background_run_error:{e}"]}

            t = threading.Thread(target=_target, daemon=True)
            t.start()
            t.join()
            return result_holder.get("res", {})
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        # no running loop available; use asyncio.run
        return asyncio.run(coro)


# End of file
