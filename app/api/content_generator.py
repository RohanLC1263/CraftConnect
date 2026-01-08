# app/api/content_generator.py
"""
ContentGenerator for CraftConnect — production-polished.

Responsibilities:
- Async-first content generation (story, market description, SEO keywords, hashtags).
- Uses centralized gemini_wrapper for robust handling.
- Deterministic safe fallbacks when offline or failed.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

# central wrapper
from app.api.gemini_wrapper import generate_text

# Load env
load_dotenv()
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() in ("1", "true", "yes")
MODEL_NAME = os.getenv("GENAI_TEXT_MODEL", "gemini-flash-latest")

# Logging
LOG_DIR = Path("logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)
logger = logging.getLogger("content_generator")
logger.setLevel(os.getenv("CONTENT_GENERATOR_LOG_LEVEL", "INFO"))
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
    logger.addHandler(ch)


# -------------------------
# Utility helpers
# -------------------------
_WORD_RE = re.compile(r"\w+")

def _word_count(text: Optional[str]) -> int:
    if not text:
        return 0
    return len(_WORD_RE.findall(text))

def _trim_to_word_limit(text: str, max_words: int) -> str:
    if not text:
        return ""
    words = _WORD_RE.findall(text)
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words])

def _ensure_range_by_trimming(text: Optional[str], min_w: int, max_w: int) -> Optional[str]:
    if not text:
        return None
    wc = _word_count(text)
    if wc < min_w:
        return None
    if wc > max_w:
        return _trim_to_word_limit(text, max_w)
    return text

_JSON_OBJ_RE = re.compile(r"\{.*\}", re.DOTALL)

def _extract_json_from_text(text: Optional[str]) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    try:
        return json.loads(t)
    except Exception:
        pass
    m = _JSON_OBJ_RE.search(t)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            pass
    return None

def _log_output(prompt: str, response_text: str, tag: str = "content"):
    try:
        ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        p = LOG_DIR / f"{tag}_{ts}.log"
        p.write_text("=== PROMPT ===\n" + prompt + "\n\n=== RESPONSE ===\n" + (response_text or ""), encoding="utf-8")
    except Exception:
        logger.exception("Failed to write content_generator log")


# -------------------------
# Deterministic fallbacks
# -------------------------
def deterministic_story(vision: Dict[str, Any]) -> str:
    craft = vision.get("craft_type", vision.get("craft_name", "handcrafted item"))
    region = vision.get("region", "a traditional region")
    materials = ", ".join(vision.get("materials", [])[:2]) or "local materials"
    techniques = ", ".join(vision.get("techniques", [])[:1]) or "traditional techniques"
    unique = ", ".join(vision.get("unique_features", [])[:3]) or "distinctive motifs"

    paragraphs = [
        f"This {craft} comes from {region}, where generations have refined {techniques}.",
        f"Made using {materials}, each piece reflects local resources and a deeply rooted cultural aesthetic.",
        f"The item features {unique}, a hallmark of the region's style, often linked to ceremonies and daily life.",
        "Skills are passed down through family workshops; the same gestures and tools travel from mentor to apprentice.",
        "Modern designers sometimes reinterpret these forms into contemporary home accents and lifestyle products.",
        "Collectors and ethical buyers value authentic pieces for their story and the livelihoods they support."
    ]
    story = " ".join(paragraphs)
    fillers = [
        "The subtle variations in color and texture are signs of handwork.",
        "Each curve and imperfection tells the tale of human touch and expertise.",
        "The finish enhances the handcrafted charm and makes each item unique."
    ]
    i = 0
    while _word_count(story) < 250 and i < 40:
        story += " " + fillers[i % len(fillers)]
        i += 1
    if _word_count(story) > 300:
        story = _trim_to_word_limit(story, 300)
    return story

def deterministic_market_description(vision: Dict[str, Any], authenticity_score: int, keywords: List[str]) -> str:
    craft = vision.get("craft_type", "handmade piece")
    region = vision.get("region", "regional")
    materials = ", ".join(vision.get("materials", [])[:2]) or "natural materials"
    base = f"Handmade {craft} from {region}, crafted with {materials}. This piece blends traditional technique with functional design."
    seo = ""
    if keywords:
        seo = " Keywords: " + ", ".join(keywords[:3]) + "."
    care = " Care: gently hand wash or wipe clean; avoid prolonged direct sunlight."
    description = base + seo + care
    while _word_count(description) < 100:
        description += " This timeless piece is suited for gifting and elevates everyday spaces."
        if _word_count(description) > 150:
            break
    if _word_count(description) > 150:
        description = _trim_to_word_limit(description, 150)
    return description


# -------------------------
# ContentGenerator class
# -------------------------
class ContentGenerator:
    """
    Async-first content generator.
    """

    def __init__(self, model_name: Optional[str] = None, enable_gemini: Optional[bool] = None):
        self.model_name = model_name or MODEL_NAME
        # We rely on wrapper to handle availability. Simple boolean here for demo logic.
        self._enable_gemini = True 
        if enable_gemini is not None:
             self._enable_gemini = enable_gemini

    # Prompt builders
    def _story_prompt(self, vision_summary: str) -> str:
        return (
            "You are an expert storyteller and cultural historian for handcrafted crafts.\n\n"
            f"Vision summary:\n{vision_summary}\n\n"
            "Return ONLY valid JSON with the fields:\n"
            '{ "title": "<short title, max 10 words>", "story": "<a culturally-authentic narrative, 250 to 300 words>", '
            '"description": "<short product blurb>", "hashtags": ["#tag1","#tag2"] }\n\n'
            "Requirements:\n- story must be 250-300 words.\n- Mention origin region, one technique, one material, and a short cultural anecdote.\n- Tone: warm, respectful. Output only JSON."
        )

    def _market_prompt(self, vision_summary: str, authenticity_score: int, keywords: List[str]) -> str:
        keywords_str = ", ".join(keywords) if keywords else ""
        return (
            "You are an e-commerce and SEO specialist for handcrafted goods.\n\n"
            f"Vision summary:\n{vision_summary}\n\n"
            f"Authenticity confidence: {authenticity_score}%\n\n"
            'Return ONLY valid JSON with: { "market_description": "<100-150 words SEO-optimized>", "seo_keywords": ["kw1","kw2"] }\n\n'
            f"Use these keywords where appropriate: {keywords_str}\n- End with a care instruction sentence."
        )

    async def _generate_once(self, prompt: str) -> str:
        """
        Calls the hardened Gemini wrapper. Raises exception if failed so caller can try next prompt adjustment.
        """
        res = await generate_text(prompt, model=self.model_name)
        if not res["ok"]:
            raise RuntimeError(f"Gemini call failed: {res.get('error_code')} - {res.get('error_message')}")
        return res["text"] or ""

    # -------------------------
    # Public API
    # -------------------------
    async def generate_fusion_suggestions(
        self,
        craft_name: str,
        craft_type: str = "",
        trends: Optional[Dict[str, Any]] = None,
        market_profile: Optional[Dict[str, Any]] = None,
        max_suggestions: int = 5,
    ) -> List[str]:
        if DEMO_MODE:
            base = craft_name or craft_type or "handcrafted piece"
            return [
                f"Use {base} motif on modern linen cushions for urban homes.",
                f"Adapt {base} pattern to minimalistic ceramic tableware.",
                f"Create a wearable line (scarves/tote bags) featuring {base} prints."
            ][:max_suggestions]

        try:
            ctx = f"Craft: {craft_name}\nType: {craft_type}"
            if trends:
                ctx += f"\nTrends: {json.dumps(trends)[:800]}"
            if market_profile:
                ctx += f"\nMarket profile: {json.dumps(market_profile)[:800]}"
            prompt = (
                "Suggest 3-5 modern fusion product or design ideas that combine the traditional craft with contemporary use.\n\n"
                "Context:\n" + ctx + "\n\nReturn a JSON array of short strings (each <= 20 words)."
            )
            raw = await self._generate_once(prompt)
            _log_output(prompt, raw, tag="fusion")
            parsed = _extract_json_from_text(raw)
            if isinstance(parsed, list):
                return [str(p) for p in parsed[:max_suggestions]]
            lines = [l.strip() for l in (raw or "").splitlines() if l.strip()]
            return lines[:max_suggestions]
        except Exception as e:
            logger.warning("generate_fusion_suggestions failed: %s", e)
            base = craft_name or craft_type or "handcrafted piece"
            return [
                f"Use {base} motif on modern cushions.",
                f"Apply {base} pattern to lampshades.",
                f"Create jewelry inspired by {base}."
            ][:max_suggestions]

    def generate_text_sync(self, prompt: str) -> str:
        """
        Synchronous text generation for agents.
        Returns raw text from the model.
        """
        try:
            return asyncio.run(self._generate_once(prompt))
        except Exception as e:
            # Fallback for sync callers if loop matching fails or model fails
            logger.error("generate_text_sync failed: %s", e)
            return ""

    async def generate_content(
        self,
        vision: Dict[str, Any],
        authenticity: Dict[str, Any],
        trend_context: Optional[Dict[str, Any]] = None,
        market_profile: Optional[Dict[str, Any]] = None,
        seasonal_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Produce content. Guarantees returning keys even on failure.
        """
        start = time.time()
        craft = vision.get("craft_type") or vision.get("craft_name") or "Handcrafted item"
        region = vision.get("region", "Unknown region")
        materials = ", ".join(vision.get("materials", [])[:3]) or "local materials"
        techniques = ", ".join(vision.get("techniques", [])[:2]) or "traditional techniques"
        uniques = "; ".join(vision.get("unique_features", [])[:3]) or ""

        vision_summary = (
            f"Craft: {craft}\nRegion: {region}\nMaterials: {materials}\nTechniques: {techniques}\nUnique_features: {uniques}"
        )

        seo_keywords: List[str] = []
        if vision.get("materials"):
            try:
                seo_keywords.append(str(vision["materials"][0]).lower())
            except Exception:
                pass
        seo_keywords += [craft.lower(), region.lower(), "handmade"]
        seo_keywords = list(dict.fromkeys(filter(None, seo_keywords)))[:8]

        # DEMO mode check
        if DEMO_MODE:
            logger.info("ContentGenerator: DEMO_MODE → deterministic outputs")
            story = deterministic_story(vision)
            description = deterministic_market_description(vision, int(authenticity.get("score", 50)), seo_keywords)
            title = f"{craft} • {region}"
            hashtags = [f"#{craft.replace(' ', '')}", f"#{region.replace(' ', '')}", "#handmade"]
            return {"title": title, "story": story, "description": description, "hashtags": hashtags, "seo_keywords": seo_keywords}

        # Attempt model-driven generation (story)
        story_prompt = self._story_prompt(vision_summary)
        story_text: Optional[str] = None
        title = f"{craft} • {region}"
        hashtags: List[str] = []

        # We keep the prompt-fixing retry loop but rely on wrapper for networking retries
        for attempt in range(2): 
            try:
                raw = await self._generate_once(story_prompt)
                _log_output(story_prompt, raw, tag="story")
                parsed = _extract_json_from_text(raw)
                if parsed and parsed.get("story"):
                    candidate = parsed.get("story")
                    ensured = _ensure_range_by_trimming(candidate, 250, 300)
                    if ensured:
                        story_text = ensured
                        title = parsed.get("title") or title
                        hashtags = parsed.get("hashtags") or []
                        break
                    else:
                        story_prompt += "\n\nEnsure 'story' is between 250 and 300 words."
                        continue
            except Exception as e:
                logger.warning("Story generation attempt %s failed (wrapper error?): %s", attempt + 1, e)
                continue

        if not story_text:
            logger.warning("Story generation exhausted attempts → deterministic fallback")
            story_text = deterministic_story(vision)

        # Market description
        market_prompt = self._market_prompt(vision_summary, int(authenticity.get("score", 50)), seo_keywords)
        market_text: Optional[str] = None
        for attempt in range(2):
            try:
                rawm = await self._generate_once(market_prompt)
                _log_output(market_prompt, rawm, tag="market")
                parsedm = _extract_json_from_text(rawm)
                if parsedm and parsedm.get("market_description"):
                    cand = parsedm.get("market_description")
                    ensured_m = _ensure_range_by_trimming(cand, 100, 150)
                    if ensured_m:
                        market_text = ensured_m
                        if parsedm.get("seo_keywords"):
                            seo_keywords = list(dict.fromkeys(seo_keywords + parsedm.get("seo_keywords")))[:10]
                        break
                    else:
                        market_prompt += "\n\nEnsure 'market_description' is between 100 and 150 words."
                        continue
            except Exception as e:
                logger.warning("Market generation attempt %s failed: %s", attempt + 1, e)
                continue

        if not market_text:
            logger.warning("Market generation failed → deterministic fallback")
            market_text = deterministic_market_description(vision, int(authenticity.get("score", 50)), seo_keywords)

        # finalize fields
        twords = title.split()
        if len(twords) > 10:
            title = " ".join(twords[:10])

        normalized_tags: List[str] = []
        for h in hashtags:
            if not isinstance(h, str):
                continue
            t = h.strip().lstrip("#")
            if t:
                normalized_tags.append(f"#{t}")
        if not normalized_tags:
            normalized_tags = [f"#{craft.replace(' ', '')}", f"#{region.replace(' ', '')}", "#handmade"]

        elapsed = time.time() - start
        logger.info("ContentGenerator: content prepared in %.2fs", elapsed)
        return {
            "title": title,
            "story": story_text,
            "description": market_text,
            "hashtags": normalized_tags,
            "seo_keywords": seo_keywords,
        }

    # Convenience sync wrapper
    def generate_content_sync(self, vision: Dict[str, Any], authenticity: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Sync wrapper for environments without async loop."""
        try:
            return asyncio.run(self.generate_content(vision, authenticity, **kwargs))
        except RuntimeError:
            import threading
            holder: Dict[str, Any] = {}
            def _target():
                try:
                    holder["res"] = asyncio.run(self.generate_content(vision, authenticity, **kwargs))
                except Exception as e:
                    holder["res"] = {"title": "", "story": "", "description": "", "hashtags": [], "seo_keywords": []}
                    logger.exception("generate_content_sync background run failed: %s", e)
            t = threading.Thread(target=_target, daemon=True)
            t.start()
            t.join()
            return holder.get("res", {"title": "", "story": "", "description": "", "hashtags": [], "seo_keywords": []})


# Module-level default factory
_default_content_generator: Optional[ContentGenerator] = None

def get_default_content_generator() -> ContentGenerator:
    global _default_content_generator
    if _default_content_generator is None:
        _default_content_generator = ContentGenerator()
    return _default_content_generator
