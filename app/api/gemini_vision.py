"""
app/api/gemini_vision.py

GeminiVision adapter (async-first, safe for Streamlit/async environments).
Now uses centralized app.api.gemini_wrapper for robustness.
"""
import os
import io
import json
import time
import logging
import uuid
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

# Issue 68: Make dotenv optional and don't call at import time
try:
    from dotenv import load_dotenv
    _DOTENV_AVAILABLE = True
except ImportError:
    load_dotenv = None
    _DOTENV_AVAILABLE = False

from PIL import Image

# Central Wrapper
from app.api.gemini_wrapper import generate_vision

# Only load dotenv if running as script, not on import
if __name__ == "__main__" and _DOTENV_AVAILABLE:
    load_dotenv()

# config
# Issue 37: Default DEMO_MODE to false for production use
DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() in ("1", "true", "yes")
USE_LOCAL_MODEL = os.getenv("USE_LOCAL_MODEL", "false").lower() in ("1", "true", "yes")
FALLBACK_DIRS = [Path("tests/demo_samples"), Path("deployment/demo_backup")]

logger = logging.getLogger("gemini_vision")
logger.setLevel(logging.INFO)

# Import local vision model (optional)
try:
    from app.api.local_vision import LocalVisionModel
    _LOCAL_MODEL_AVAILABLE = True
except Exception as e:
    LocalVisionModel = None
    _LOCAL_MODEL_AVAILABLE = False
    logger.warning(f"Local vision model not available: {e}")


def _find_fallback_by_basename(image_path: str) -> Optional[Dict[str, Any]]:
    base = Path(image_path).stem
    for d in FALLBACK_DIRS:
        candidate = d / f"{base}.json"
        if candidate.exists():
            try:
                return json.loads(candidate.read_text(encoding="utf-8"))
            except Exception as e:
                logger.warning("Failed to load fallback %s: %s", candidate, e)
    return None


def _load_generic_fallback() -> Optional[Dict[str, Any]]:
    for d in FALLBACK_DIRS:
        if not d.exists():
            continue
        for p in d.iterdir():
            if p.suffix.lower() == ".json":
                try:
                    return json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    continue
    return None


class GeminiVision:
    """
    Async-capable adapter for Gemini / Generative Vision using centralized wrapper.
    """

    def __init__(self, model_name: str = "gemini-flash-latest"):
        self.model_name = model_name
        self.correlation_prefix = "GV"
        self.local_model = None
        
        if USE_LOCAL_MODEL and _LOCAL_MODEL_AVAILABLE:
            try:
                self.local_model = LocalVisionModel()
                logger.info("Local vision model enabled (BLIP)")
            except Exception as e:
                logger.error(f"Failed to initialize local model: {e}")
                self.local_model = None
        
    def _build_prompt(self) -> str:
        return (
            "Analyze this craft image. Return ONLY valid JSON with fields like:\n"
            '{"craft_type","materials","techniques","region","quality_level","unique_features","market_appeal","cultural_significance","fusion_potential","authenticity_confidence"}\n'
            "Keep JSON compact and valid."
        )

    def _parse_model_output(self, raw_text: str, correlation_id: str) -> Dict[str, Any]:
        tidied = raw_text.strip()
        if tidied.startswith("```") and tidied.endswith("```"):
            tidied = "\n".join(line for line in tidied.splitlines() if not line.strip().startswith("```")).strip()
        if tidied.lower().startswith("json"):
            tidied = tidied[4:].strip()

        try:
            parsed = json.loads(tidied)
        except Exception:
            start = tidied.find("{")
            end = tidied.rfind("}")
            if start != -1 and end != -1 and end > start:
                snippet = tidied[start:end+1]
                try:
                    parsed = json.loads(snippet)
                except Exception:
                    logger.warning("[%s] Failed to parse JSON snippet; returning raw fallback", correlation_id)
                    return {"error": "parse_failed", "raw": tidied}
            else:
                logger.warning("[%s] Failed to parse model output; returning raw fallback", correlation_id)
                return {"error": "parse_failed", "raw": tidied}

        # Ensure canonical keys and safe types
        out = {
            "craft_type": parsed.get("craft_type", "Unknown"),
            "craft_id": parsed.get("craft_id"),
            "materials": parsed.get("materials") if isinstance(parsed.get("materials"), list) else ([parsed.get("materials")] if parsed.get("materials") else []),
            "techniques": parsed.get("techniques") if isinstance(parsed.get("techniques"), list) else ([parsed.get("techniques")] if parsed.get("techniques") else []),
            "region": parsed.get("region") or parsed.get("origin") or "Unknown",
            "quality_level": parsed.get("quality_level", "intermediate"),
            "unique_features": parsed.get("unique_features") if isinstance(parsed.get("unique_features"), list) else ([parsed.get("unique_features")] if parsed.get("unique_features") else []),
            "market_appeal": parsed.get("market_appeal"),
            "cultural_significance": parsed.get("cultural_significance"),
            "fusion_potential": parsed.get("fusion_potential"),
            "authenticity_confidence": parsed.get("authenticity_confidence"),
            "raw": parsed
        }

        try:
            if out["authenticity_confidence"] is not None:
                out["authenticity_confidence"] = int(out["authenticity_confidence"])
        except Exception:
            out["authenticity_confidence"] = None

        return out

    async def analyze_craft_async(self, image_path: str) -> Dict[str, Any]:
        correlation_id = f"{self.correlation_prefix}-{uuid.uuid4().hex[:8]}"
        logger.info("[%s] analyze_craft_async start: %s", correlation_id, image_path)
        
        p = Path(image_path)
        if not p.exists():
            logger.error("[%s] File not found: %s", correlation_id, image_path)
            raise FileNotFoundError(image_path)

        # PRIORITY 1: Local
        if self.local_model is not None:
            logger.info("[%s] Using local vision model (BLIP)", correlation_id)
            try:
                result = self.local_model.analyze_craft(image_path)
                result.update({
                    "correlation_id": correlation_id,
                    "timestamp": datetime.now().isoformat()
                })
                return result
            except Exception as e:
                logger.error("[%s] Local model failed: %s, falling back to Gemini", correlation_id, e)

        # PRIORITY 2: Demo Mode / Fallback Loop (Manual check before calling API)
        # Note: wrapper handles retry/backoff, but we handle the high-level fallback for "demo mode" here.
        if DEMO_MODE:
             # Fast track to fallback
             pass 
        else:
             # Try Gemini
             try:
                img = Image.open(p)
                if img.mode != "RGB":
                    img = img.convert("RGB")
                buffered = io.BytesIO()
                img.save(buffered, format="JPEG", quality=90)
                image_bytes = buffered.getvalue()

                prompt = self._build_prompt()
                
                # Call hardened wrapper
                res = await generate_vision(prompt, image_bytes, model=self.model_name)
                
                if res["ok"]:
                    parsed = self._parse_model_output(res["text"], correlation_id)
                    parsed.update({"correlation_id": correlation_id, "timestamp": datetime.now().isoformat()})
                    return parsed
                else:
                    logger.error("[%s] Gemini call failed: %s - %s", correlation_id, res["error_code"], res["error_message"])
                    # If failed, fall through to fallback
             except Exception as e:
                 logger.exception("[%s] Unexpected exception in Gemini path: %s", correlation_id, e)

        # PRIORITY 3: Fallbacks
        logger.info("[%s] Entering fallback path (DemoMode=%s)", correlation_id, DEMO_MODE)
        fb = _find_fallback_by_basename(image_path)
        if fb:
            fb.update({"correlation_id": correlation_id, "timestamp": datetime.now().isoformat()})
            return fb
        
        gen_fb = _load_generic_fallback()
        if gen_fb:
            gen_fb.update({"correlation_id": correlation_id, "timestamp": datetime.now().isoformat()})
            return gen_fb
            
        raise RuntimeError("No vision result available (Gemini failed/disabled and no fallbacks found)")


    # ---- compatibility methods ----

    async def analyze_image(self, image_path: str) -> Dict[str, Any]:
        return await self.analyze_craft_async(image_path)

    def analyze_craft(self, image_path: str) -> Dict[str, Any]:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = None

        if loop is None or not loop.is_running():
            return asyncio.run(self.analyze_craft_async(image_path))

        result = {}
        exc = {}

        def _worker():
            new_loop = None
            try:
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                result["value"] = new_loop.run_until_complete(self.analyze_craft_async(image_path))
            except Exception as e:
                exc["error"] = e
            finally:
                try:
                    if new_loop is not None:
                        new_loop.close()
                except Exception:
                    pass

        import threading as _threading
        thread = _threading.Thread(target=_worker, daemon=True)
        thread.start()
        # Issue 38: Add timeout to prevent indefinite blocking
        thread.join(timeout=60)
        
        if thread.is_alive():
            logger.error("Vision analysis timed out after 60 seconds")
            raise TimeoutError("Vision analysis timed out")
        
        if "error" in exc:
            raise exc["error"]
        return result.get("value")
