# app/orchestrator/heritage_pipeline.py
"""
Heritage pipeline orchestrator

Responsibilities:
- Take an input image path and produce a unified package dict containing:
  story, description, seo_keywords, authenticity, pricing, fusion_suggestions,
  palette, tts_path, reel_path, exports (platform JSONs)
- Defensive imports / fallbacks so the pipeline still returns useful demo outputs.
- Simple file-cache for produced artifacts (audio + package JSON).
"""

import os
import json
import hashlib
import logging
from pathlib import Path
from typing import Dict, Any, Optional

# Logging
logger = logging.getLogger("heritage_pipeline")
logger.setLevel(logging.INFO)
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.addHandler(ch)

# Local storage paths
ROOT = Path.cwd()
DATA_DIR = Path(os.getenv("CRAFTCONNECT_DATA_DIR", ROOT / "data"))
AUDIO_CACHE = DATA_DIR / "audio_cache"
AUDIO_OUT = DATA_DIR / "audio_outputs"
EXPORTS_DIR = DATA_DIR / "exports"

for p in (AUDIO_CACHE, AUDIO_OUT, EXPORTS_DIR):
    p.mkdir(parents=True, exist_ok=True)


# ---------- Defensive imports ----------
try:
    from app.core.craft_analyzer import analyze_image
except Exception as e:
    logger.warning("craft_analyzer not available: %s", e)

    def analyze_image(image_path: str) -> Dict[str, Any]:
        # deterministic fallback vision summary
        return {
            "craft_type": "handcrafted item",
            "materials": ["local materials"],
            "techniques": ["handmade"],
            "region": "Unknown region",
            "unique_features": [],
        }


try:
    from app.api.content_generator import ContentGenerator
except Exception as e:
    logger.warning("content_generator not available: %s", e)

    class ContentGenerator:
        def __init__(self, *a, **k):
            pass

        async def generate_content(self, vision: dict, authenticity_score: int = 80, **kwargs):
            # deterministic fallback
            story = (
                "This handcrafted item comes from {region}. Made using {materials}, "
                "it carries traditional significance and local craftsmanship."
            ).format(region=vision.get("region", "a region"), materials=", ".join(vision.get("materials", [])))
            return {
                "title": f"{vision.get('craft_type','Handmade')} from {vision.get('region','Region')}",
                "story": story,
                "description": story[:150],
                "seo_keywords": ["handmade", "traditional", vision.get("craft_type", "craft")],
                "hashtags": ["#handmade", "#heritage"],
            }


try:
    from app.helpers.authenticity_validator import score_authenticity
except Exception as e:
    logger.warning("authenticity_validator not available: %s", e)

    def score_authenticity(vision: dict) -> Dict[str, Any]:
        return {"score": 75, "confidence": 0.8, "reasons": ["materials match regional patterns"]}


try:
    # Market / pricing adapter
    from app.api.pricing_intel import analyze_pricing
except Exception as e:
    logger.warning("pricing_intel not available: %s", e)

    def analyze_pricing(craft_meta: dict, market: str = "in") -> Dict[str, Any]:
        return {"economy": 12, "mid": 45, "premium": 110, "currency": "USD", "rationale": ["mock snapshot used"]}


try:
    from app.api.voice_synthesis import generate_voice
except Exception as e:
    logger.warning("voice_synthesis not available: %s", e)

    def generate_voice(story_text: str, lang: str = "en", out_path: Optional[str] = None) -> str:
        # create small silence file as fallback
        out_path = out_path or str(AUDIO_OUT / "fallback_silence.mp3")
        Path(out_path).write_bytes(b"")  # placeholder zero-byte file
        return out_path


try:
    from app.helpers.reel_generator import build_reel
except Exception as e:
    logger.warning("reel_generator not available: %s", e)

    def build_reel(image_path: str, captions: list, audio_path: Optional[str], out_path: Optional[str] = None) -> str:
        out_path = out_path or str(EXPORTS_DIR / "fallback_reel.mp4")
        Path(out_path).write_bytes(b"")
        return out_path


try:
    from app.api.export_manager import export_package
except Exception as e:
    logger.debug("export_manager not available: %s", e)

    def export_package(craft_id: str, package: dict, out_dir: Optional[str] = None) -> str:
        out_dir = Path(out_dir or EXPORTS_DIR)
        out_dir.mkdir(parents=True, exist_ok=True)
        fn = out_dir / f"{craft_id}_package.json"
        fn.write_text(json.dumps(package, indent=2, ensure_ascii=False), encoding="utf-8")
        return str(fn)


# ---------- Helpers ----------
def _hash_text(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        if p is None:
            p = ""
        h.update(p.encode("utf-8"))
    return h.hexdigest()


def _cache_package_write(craft_id: str, package: dict) -> str:
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    outp = EXPORTS_DIR / f"{craft_id}_unified.json"
    outp.write_text(json.dumps(package, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(outp)


# ---------- Main function ----------
def run_heritage_pipeline(image_path: str, lang: str = "en", market: str = "in", force: bool = False) -> Dict[str, Any]:
    """
    Run the full pipeline synchronously (uses sync wrappers for async components where needed).
    Returns a dict with keys:
      craft_id, image_path, vision, content, authenticity, pricing, palette, tts_path, reel_path, export_path
    """
    if not Path(image_path).exists():
        raise FileNotFoundError(f"image_path not found: {image_path}")

    logger.info("Starting pipeline for %s (lang=%s)", image_path, lang)

    # 1) Vision / craft analysis
    try:
        vision = analyze_image(image_path)
    except Exception as e:
        logger.exception("analyze_image failed: %s", e)
        vision = {
            "craft_type": "unknown",
            "materials": [],
            "techniques": [],
            "region": "unknown",
            "unique_features": [],
        }

    # craft id: deterministic from image hash
    image_hash = _hash_text(str(Path(image_path).stat().st_mtime), image_path)
    craft_id = f"craft_{image_hash[:10]}"

    # 2) Authenticity scoring
    try:
        authenticity = score_authenticity(vision)
    except Exception as e:
        logger.exception("authenticity scoring failed: %s", e)
        authenticity = {"score": 50, "confidence": 0.5, "reasons": ["authenticity check fallback"]}

    # 3) Content generation
    cg = ContentGenerator()
    try:
        # content generator may be async; call sync-friendly if method is coroutine
        import asyncio

        if hasattr(cg, "generate_content"):
            gen = cg.generate_content(vision, authenticity_score=int(authenticity.get("score", 50)))
            if asyncio.iscoroutine(gen):
                content = asyncio.get_event_loop().run_until_complete(gen)
            else:
                content = gen
        else:
            content = {}
    except Exception as e:
        logger.exception("content generation failed: %s", e)
        content = {
            "title": f"{vision.get('craft_type','Handmade')} from {vision.get('region','Region')}",
            "story": "Fallback story: handcrafted piece with deep roots in local tradition.",
            "description": "Fallback description.",
            "seo_keywords": ["handmade", "traditional"],
            "hashtags": ["#handmade"],
        }

    # 4) Pricing Intelligence
    try:
        pricing = analyze_pricing({**vision, **content}, market=market)
    except Exception as e:
        logger.exception("pricing analysis failed: %s", e)
        pricing = {"economy": None, "mid": None, "premium": None, "currency": "USD", "rationale": ["pricing fallback"]}

    # 5) Palette extraction (if color helper available in craft analyzer or helpers)
    palette = vision.get("palette") if isinstance(vision, dict) else None

    # 6) TTS (caching by story+lang)
    story_text = content.get("story") or content.get("description") or ""
    tts_hash = _hash_text(story_text, lang)
    tts_filename = AUDIO_OUT / f"{craft_id}_{tts_hash[:10]}.mp3"
    if not tts_filename.exists() or force:
        try:
            tts_path = generate_voice(story_text, lang=lang, out_path=str(tts_filename))
        except Exception as e:
            logger.exception("generate_voice failed: %s", e)
            tts_path = generate_voice(story_text, lang="en", out_path=str(tts_filename))
    else:
        tts_path = str(tts_filename)

    # 7) Reel generation (short demo: 3 captions from story split)
    try:
        captions = []
        st = story_text.strip()
        if st:
            # split into three roughly even parts
            words = st.split()
            n = max(1, len(words) // 3)
            captions = [" ".join(words[i:i + n]) for i in range(0, min(len(words), n * 3), n)]
        reel_path = str(EXPORTS_DIR / f"{craft_id}_reel.mp4")
        # build_reel should be sync; if async, handle similarly to content
        out_reel = build_reel(image_path, captions[:3], tts_path, out_path=reel_path)
        reel_path = out_reel
    except Exception as e:
        logger.exception("reel generation failed: %s", e)
        reel_path = ""

    # 8) Exports (platform JSONs + unified package)
    package = {
        "craft_id": craft_id,
        "image_path": image_path,
        "vision": vision,
        "content": content,
        "authenticity": authenticity,
        "pricing": pricing,
        "palette": palette,
        "tts_path": tts_path,
        "reel_path": reel_path,
    }
    try:
        export_path = export_package(craft_id, package)
    except Exception as e:
        logger.exception("export package failed: %s", e)
        export_path = _cache_package_write(craft_id, package)

    # write unified package JSON to exports (always)
    _cache_package_write(craft_id, package)

    logger.info("Pipeline finished for %s -> craft_id=%s", image_path, craft_id)
    return {**package, "export_path": export_path}

