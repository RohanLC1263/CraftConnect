# app/core/craft_adapter.py
"""
CraftAnalyzerAdapter — compatibility shim that exposes a stable run_pipeline(path, craft_id=None)
signature used by the UI and orchestrator.

This adapter wraps your existing app.core.craft_analyzer.CraftAnalyzer class (if present)
and will call analyze_craft_photo (async) or analyze_craft_photo_sync (sync) as available.
It normalizes outputs into the canonical craft_data dict expected by UI/export flows.

Canonical output (dict) includes:
{
  "request_id": "...",
  "craft_id": "...",
  "image_path": "...",
  "image_filename": "...",
  "analysis": { ... },
  "content": { ... },
  "market": { ... },
  "authenticity": { ... },
  "narration_path": "...",   # optional
  "status": "completed" | "fallback" | "failed"
}
"""

from __future__ import annotations

import os
import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger("craft_adapter")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() in ("1", "true", "yes")

# Try to import the project's craft analyzer
_core_module = None
try:
    from app.core import craft_analyzer as _core_module  # type: ignore
except Exception:
    try:
        import craft_analyzer as _core_module  # type: ignore
    except Exception:
        _core_module = None

# Demo fallback loader
def _load_demo_fallback(path: Optional[str] = None) -> Dict[str, Any]:
    demo_path = Path("data") / "demo_samples" / "sample_results.json"
    if path:
        p = Path(path)
        alt = p.parent / f"{p.stem}_demo.json"
        if alt.exists():
            try:
                return json.loads(alt.read_text(encoding="utf-8"))
            except Exception:
                pass
    if demo_path.exists():
        try:
            return json.loads(demo_path.read_text(encoding="utf-8"))
        except Exception:
            logger.exception("Failed to parse demo sample_results.json")
    # Minimal fallback
    return {
        "request_id": "demo_req",
        "craft_id": "demo_craft",
        "image_path": path or "",
        "image_filename": Path(path).name if path else "",
        "analysis": {"craft_type": "Unknown", "materials": [], "techniques": [], "region": "Unknown"},
        "content": {"title": "Demo Craft", "story": "This is a demo auto-generated story."},
        "market": {},
        "authenticity": {"score": 50, "confidence": 0.5},
        "status": "fallback"
    }

class CraftAnalyzerAdapter:
    """
    Adapter that exposes run_pipeline(path, craft_id=None) synchronously.
    It attempts to instantiate app.core.craft_analyzer.CraftAnalyzer and call:
      - analyze_craft_photo (async) or
      - analyze_craft_photo_sync (sync)
    as available. If neither exists, adapter falls back to DEMO results.
    """

    def __init__(self, *args, **kwargs):
        self._impl = None
        if _core_module is not None:
            impl_class = getattr(_core_module, "CraftAnalyzer", None)
            if impl_class:
                try:
                    # instantiate real analyzer
                    self._impl = impl_class(*args, **kwargs)
                    logger.info("CraftAnalyzerAdapter: wrapped app.core.craft_analyzer.CraftAnalyzer")
                except Exception as e:
                    logger.exception("Failed to instantiate CraftAnalyzer: %s", e)
                    self._impl = None
            else:
                logger.debug("app.core.craft_analyzer has no CraftAnalyzer class")
        else:
            logger.debug("app.core.craft_analyzer module not available")

        if not self._impl:
            logger.warning("CraftAnalyzerAdapter running without a real analyzer (DEMO/fallback mode)")

    def _call_impl(self, path: str, craft_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Try calling common analyzer methods and normalizing output.
        Prefers:
          1) analyze_craft_photo (async) via analyze_craft_photo_sync wrapper
          2) analyze_craft_photo_sync (sync)
          3) other fallback names
        """
        if not self._impl:
            raise RuntimeError("No analyzer implementation available")

        # If the impl has an explicit synchronous wrapper, use it directly
        if hasattr(self._impl, "analyze_craft_photo_sync"):
            try:
                return self._impl.analyze_craft_photo_sync(path, craft_id=craft_id)
            except Exception:
                logger.exception("analyze_craft_photo_sync failed")

        # If the impl exposes async analyze_craft_photo, try to call it using its sync wrapper if available
        if hasattr(self._impl, "analyze_craft_photo"):
            try:
                # Many implementations provide a run_coroutine_in_new_loop helper; attempt to use it
                try:
                    from app.helpers.async_runner import run_coroutine_in_new_loop  # type: ignore
                except Exception:
                    run_coroutine_in_new_loop = None

                coro = self._impl.analyze_craft_photo(path, craft_id=craft_id)
                if run_coroutine_in_new_loop:
                    return run_coroutine_in_new_loop(coro)
                # Otherwise, try to run using asyncio.run
                import asyncio
                return asyncio.run(coro)
            except Exception:
                logger.exception("analyze_craft_photo invocation failed")

        # Fallback alternative method names to try (sync)
        alt_names = ["analyze_image", "analyze_craft", "analyze", "run", "process"]
        for name in alt_names:
            fn = getattr(self._impl, name, None)
            if callable(fn):
                try:
                    return fn(path)
                except Exception:
                    logger.exception("impl.%s failed", name)

        # Batch variants
        for name in ("process_files", "batch_analyze"):
            fn = getattr(self._impl, name, None)
            if callable(fn):
                try:
                    out = fn([path])
                    if isinstance(out, (list, tuple)) and out:
                        return out[0]
                    return out
                except Exception:
                    logger.exception("impl.%s failed", name)

        raise RuntimeError("No compatible method found on analyzer implementation")

    def run_pipeline(self, path: str, craft_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Stable public method used by UI. Returns normalized dict and never raises unless fatal.
        """
        try:
            if not self._impl:
                logger.info("CraftAnalyzerAdapter: returning DEMO fallback for %s", path)
                return _load_demo_fallback(path)

            res = self._call_impl(path, craft_id=craft_id)

            if not isinstance(res, dict):
                logger.warning("Wrapped analyzer returned non-dict; wrapping it now")
                res = {"result": res}

            # Normalize core fields
            res.setdefault("request_id", res.get("request_id") or craft_id or f"req_{Path(path).stem}_{int(time.time())}")
            res.setdefault("craft_id", res.get("craft_id") or craft_id or res.get("request_id"))
            res.setdefault("image_path", res.get("image_path") or path)
            res.setdefault("image_filename", res.get("image_filename") or Path(res.get("image_path") or path).name)
            res.setdefault("analysis", res.get("analysis") or {})
            res.setdefault("content", res.get("content") or {})
            res.setdefault("market", res.get("market") or {})
            res.setdefault("authenticity", res.get("authenticity") or {})
            res.setdefault("status", res.get("status") or "completed")

            return res
        except Exception as e:
            logger.exception("run_pipeline failed for %s: %s", path, e)
            if DEMO_MODE:
                return _load_demo_fallback(path)
            return {
                "request_id": craft_id or f"req_{Path(path).stem}_{int(time.time())}",
                "craft_id": craft_id or f"craft_{Path(path).stem}_{int(time.time())}",
                "image_path": path,
                "image_filename": Path(path).name,
                "analysis": {},
                "content": {},
                "market": {},
                "authenticity": {},
                "status": "failed",
                "error": str(e)
            }

# module-level default adapter
_default_adapter: Optional[CraftAnalyzerAdapter] = None

def get_default_craft_analyzer() -> CraftAnalyzerAdapter:
    global _default_adapter
    if _default_adapter is None:
        _default_adapter = CraftAnalyzerAdapter()
    return _default_adapter

# quick smoke CLI
if __name__ == "__main__":
    import argparse, pprint
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=str, default="data/demo_samples/pottery_jaipur_01.jpg")
    args = parser.parse_args()
    ad = get_default_craft_analyzer()
    try:
        out = ad.run_pipeline(args.path, craft_id="test123")
        pprint.pprint(out)
    except Exception:
        logger.exception("Adapter smoke test failed")
