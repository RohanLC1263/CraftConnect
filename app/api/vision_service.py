# app/api/vision_service.py
from __future__ import annotations
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger("vision_service")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

# Try optional Gemini SDK (follow content_generator style)
try:
    import google.generativeai as genai  # type: ignore
    _GENAI_AVAILABLE = True
except Exception:
    genai = None  # type: ignore
    _GENAI_AVAILABLE = False

# config from env
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "") or None
DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() in ("1", "true", "yes")
USE_FALLBACK = os.getenv("USE_FALLBACK_DATA", "true").lower() in ("1", "true", "yes")
FALLBACK_PATH = os.getenv("FALLBACK_DATA_PATH", "data/demo_samples/sample_results.json")

def _load_fallback_for_image(image_path: str) -> Optional[Dict[str, Any]]:
    """
    If demo fallback exists, try to return a matching sample by filename, or the first sample.
    """
    try:
        p = Path(FALLBACK_PATH)
        if not p.exists():
            return None
        data = json.loads(p.read_text(encoding="utf-8"))
        stem = Path(image_path).stem.lower()
        # expect list of samples
        if isinstance(data, list):
            for s in data:
                fname = str(s.get("image_filename", "")).lower()
                if fname and Path(fname).stem.lower() in stem:
                    return s
            # otherwise return first
            return data[0] if data else None
        if isinstance(data, dict):
            return data
        return None
    except Exception as e:
        logger.exception("Failed to load fallback data: %s", e)
        return None

def _heuristic_from_filename(image_path: str) -> Dict[str, Any]:
    """
    Simple heuristic extractor from filename (useful in demo).
    """
    stem = Path(image_path).stem.lower()
    craft_type = "handcrafted item"
    region = ""
    if "pottery" in stem or "potter" in stem or "clay" in stem:
        craft_type = "Pottery"
    elif "textile" in stem or "saree" in stem or "weave" in stem:
        craft_type = "Textile"
    elif "wood" in stem or "carving" in stem:
        craft_type = "Woodwork"
    elif "brass" in stem or "metal" in stem:
        craft_type = "Metalwork"
    # region hints
    if "kannada" in stem or "karnataka" in stem or "mysore" in stem:
        region = "Karnataka"
    elif "jaipur" in stem or "rajasthan" in stem:
        region = "Rajasthan"
    materials = ["local material"]
    techniques = ["handmade"]
    return {
        "craft_type": craft_type,
        "craft_name": craft_type,
        "materials": materials,
        "techniques": techniques,
        "region": region,
        "unique_features": [],
        "image_filename": Path(image_path).name,
    }

def analyze_craft_image(image_path: str) -> Dict[str, Any]:
    """
    Return a structured dict:
    { craft_type, craft_name, materials, techniques, region, unique_features, image_filename }
    Uses Gemini Vision when available (and GEMINI_API_KEY set), otherwise deterministic fallback.
    """
    logger.info("analyze_craft_image: image_path=%s DEMO_MODE=%s", image_path, DEMO_MODE)
    # 1) DEMO / fallback
    if DEMO_MODE or not (GEMINI_API_KEY and _GENAI_AVAILABLE):
        logger.info("Using DEMO/FALLBACK analysis for %s", image_path)
        fallback = None
        if USE_FALLBACK:
            fallback = _load_fallback_for_image(image_path)
        if fallback:
            # ensure required keys exist
            result = {
                "craft_type": fallback.get("craft_type", fallback.get("craft_name", "handcrafted item")),
                "craft_name": fallback.get("craft_name", fallback.get("craft_type", "")),
                "materials": fallback.get("materials", []),
                "techniques": fallback.get("techniques", []),
                "region": fallback.get("region", ""),
                "unique_features": fallback.get("unique_features", []),
                "image_filename": Path(image_path).name,
            }
            return result
        # if no fallback file, use filename heuristics
        return _heuristic_from_filename(image_path)

    # 2) live Gemini Vision (Issue 35, 59: Use proper SDK pattern)
    try:
        # Issue 35: Use GenerativeModel.generate_content instead of genai.predict
        if not GEMINI_API_KEY:
            logger.warning("No GEMINI_API_KEY, falling back to heuristics")
            return _heuristic_from_filename(image_path)
        
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        
        # Load image and convert to PIL Image for SDK
        from PIL import Image as PILImage
        import io
        
        img = PILImage.open(image_path)
        if img.mode != "RGB":
            img = img.convert("RGB")
        
        prompt = (
            "Analyze this image of a craft. Return JSON with keys: craft_type, craft_name, "
            "materials (list), techniques (list), region (string), unique_features (list)."
        )
        
        # Issue 35: Use proper multimodal generate_content
        response = model.generate_content([prompt, img])
        text = response.text
        
        # Try to parse JSON block
        try:
            # Strip markdown code blocks if present
            if "```" in text:
                import re
                json_match = re.search(r'```(?:json)?\s*(.*?)```', text, re.DOTALL)
                if json_match:
                    text = json_match.group(1).strip()
            parsed = json.loads(text)
            return {
                "craft_type": parsed.get("craft_type", ""),
                "craft_name": parsed.get("craft_name", parsed.get("craft_type", "")),
                "materials": parsed.get("materials", []),
                "techniques": parsed.get("techniques", []),
                "region": parsed.get("region", ""),
                "unique_features": parsed.get("unique_features", []),
                "image_filename": Path(image_path).name,
            }
        except Exception:
            # fallback to heuristic if response not JSON
            logger.warning("Gemini response not parseable JSON, falling back to heuristics")
            return _heuristic_from_filename(image_path)
    except Exception as e:
        logger.exception("Gemini Vision call failed: %s", e)
        return _heuristic_from_filename(image_path)
