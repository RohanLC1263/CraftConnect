# app/api/market_intelligence.py
"""
Market Intelligence (demo-polished)

Public:
 - class MarketIntelligence: async analyze(craft_type, materials, region) -> dict containing
     pricing, trends, fusion_ideas, seasonal_opportunities, source
 - summarize_for_mentor(craft_meta, country) -> concise summary dict for the Mentor UI

Deterministic fallback and caching make this safe for a demo without API keys.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional

# Optional Gemini
try:
    import google.generativeai as genai  # type: ignore
    GEMINI_AVAILABLE = True
except Exception:
    genai = None
    GEMINI_AVAILABLE = False

# Optional fuzzy libs
try:
    from rapidfuzz import process, fuzz  # type: ignore
    RAPIDFUZZ_AVAILABLE = True
except Exception:
    process = None
    fuzz = None
    RAPIDFUZZ_AVAILABLE = False

# Try to use local pricing if present
try:
    from app.api.pricing_intel import recommend_price  # type: ignore
except Exception:
    recommend_price = None

logger = logging.getLogger("market_intelligence")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(os.getenv("MARKET_INTEL_LOG", "INFO"))

CACHE_DIR = Path("data/market_cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)
TTL_SECONDS = int(os.getenv("MARKET_CACHE_TTL", "3600"))
API_CONCURRENCY = int(os.getenv("MARKET_INTEL_CONCURRENCY", "3"))
API_SEMAPHORE = asyncio.Semaphore(API_CONCURRENCY)

# Issue 55: Use valid model name for current SDK
MODEL_NAME = os.getenv("GENAI_TEXT_MODEL", "gemini-1.5-flash")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() in ("1", "true", "yes")

KNOWN_CRAFTS = ["Pottery", "Textile", "Woodwork", "Metalwork", "Painting", "Jewelry", "Basketry"]
KNOWN_REGIONS = ["Rajasthan", "Karnataka", "Tamil Nadu", "West Bengal", "Gujarat", "Kerala"]
KNOWN_MATERIALS = ["Clay", "Cotton", "Silk", "Wool", "Brass", "Copper", "Silver", "Wood"]

REQUIRED_KEYS = ["pricing", "trends", "fusion_ideas", "seasonal_opportunities"]

from cachetools import TTLCache

# P1-4: Fix Memory Leaks
# Use LRU Cache with TTL (max 100 items, 1 hour)
_memory_cache = TTLCache(maxsize=100, ttl=3600)
# Metrics capped manually in usage, initialized here
_metrics = {"calls": 0, "success": 0, "failures": 0, "cache_hits_memory": 0, "cache_hits_disk": 0, "latencies": []}

def _cache_key(craft_type: str, materials: List[str], region: str) -> str:
    key_raw = f"{craft_type.lower()}|{','.join(sorted([m.lower() for m in materials]))}|{region.lower()}"
    return hashlib.sha1(key_raw.encode("utf-8")).hexdigest()

def _disk_cache_path(key: str) -> Path:
    return CACHE_DIR / f"{key}.json"

def _load_from_disk(key: str) -> Optional[Dict[str, Any]]:
    p = _disk_cache_path(key)
    try:
        if p.exists() and (time.time() - p.stat().st_mtime) < TTL_SECONDS:
            return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        logger.exception("Failed to read disk cache %s", p)
    return None

def _save_to_disk(key: str, data: Dict[str, Any]) -> None:
    try:
        p = _disk_cache_path(key)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
    except Exception:
        logger.exception("Failed to write disk cache %s", key)

def _safe_parse_json_block(text: str) -> Optional[Dict[str, Any]]:
    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start == -1 or end <= start:
            return None
        candidate = text[start:end]
        return json.loads(candidate)
    except Exception:
        return None

# Deterministic fallback builder (always returns REQUIRED_KEYS)
def _deterministic_fallback(craft_type: str, materials: List[str], region: str) -> Dict[str, Any]:
    ct = (craft_type or "Handmade").lower()
    base_low, base_high = 10.0, 50.0
    if "pottery" in ct:
        base_low, base_high = 15.0, 80.0
    elif "textile" in ct or "weave" in ct:
        base_low, base_high = 20.0, 150.0
    elif "wood" in ct:
        base_low, base_high = 40.0, 300.0
    if any("silk" in m.lower() for m in materials or []):
        base_low *= 1.5
        base_high *= 1.5

    pricing = {"min_price": round(base_low, 2), "max_price": round(base_high, 2), "currency": "INR", "justification": f"Deterministic fallback for {craft_type}."}
    trends = ["sustainable materials", "handcrafted homeware", "limited-edition gifts"]
    fusion_ideas = [f"Modern accessory inspired by {craft_type}", f"Home decor reinterpretation of {craft_type} motifs"]
    seasonal = ["Festival gifting (Diwali)", "Wedding season curated sets"]
    return {"pricing": pricing, "trends": trends, "fusion_ideas": fusion_ideas, "seasonal_opportunities": seasonal, "source": "deterministic_fallback"}

class MarketIntelligence:
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or MODEL_NAME
        self._client_ready = False
        if GEMINI_AVAILABLE and GEMINI_API_KEY:
            try:
                genai.configure(api_key=GEMINI_API_KEY)
                self._client_ready = True
                logger.info("MarketIntelligence: Gemini configured")
            except Exception:
                logger.warning("MarketIntelligence: Gemini configure failed - using fallback")

    async def _call_gemini_async(self, prompt: str) -> str:
        if not self._client_ready:
            raise RuntimeError("Gemini not configured")
        def _sync_call():
            try:
                # Issue 55: Use GenerativeModel consistently
                if hasattr(genai, "GenerativeModel"):
                    m = genai.GenerativeModel(self.model_name)
                    r = m.generate_content(prompt)
                    return getattr(r, "text", str(r))
                return ""
            except Exception as e:
                logger.exception("Gemini call error: %s", e)
                return ""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, _sync_call)

    async def analyze(self, craft_type: str, materials: List[str], region: str) -> Dict[str, Any]:
        """
        Analyze market and always return required keys + 'source'.
        """
        _metrics["calls"] += 1
        craft_type = (craft_type or "").strip()
        region = (region or "").strip()
        materials = [m for m in (materials or []) if m]

        key = _cache_key(craft_type or "unknown", materials, region or "unknown")

        # Memory cache
        mem = _memory_cache.get(key)
        if mem and (time.time() - mem.get("_ts", 0) < TTL_SECONDS):
            _metrics["cache_hits_memory"] += 1
            _metrics["success"] += 1
            # Issue 40: Use .get() with defaults to prevent KeyError on corrupted cache
            out = {k: mem.get(k, _deterministic_fallback(craft_type, materials, region).get(k)) for k in REQUIRED_KEYS}
            out["source"] = mem.get("source", "memory_cache")
            return out

        # Disk cache
        disk = _load_from_disk(key)
        if disk:
            # Issue 40: Validate cache has required keys
            if all(k in disk for k in REQUIRED_KEYS):
                _metrics["cache_hits_disk"] += 1
                _memory_cache[key] = {**disk, "_ts": time.time()}
                _metrics["success"] += 1
                out = {k: disk.get(k) for k in REQUIRED_KEYS}
                out["source"] = disk.get("source", "disk_cache")
                return out
            else:
                # Corrupted cache, delete and fall through
                logger.warning("Corrupted cache entry %s, ignoring", key)
                try:
                    _disk_cache_path(key).unlink(missing_ok=True)
                except Exception:
                    pass

        # Demo mode / no Gemini
        if DEMO_MODE or not self._client_ready:
            data = _deterministic_fallback(craft_type or "Handmade", materials or [], region or "Unknown")
            # optionally augment pricing via recommend_price if available
            if recommend_price:
                try:
                    rp = recommend_price(craft_type or "unknown", materials=materials or [], apply_trend=False, currency="INR")
                    pricing = {"min_price": rp.get("min"), "max_price": rp.get("max"), "currency": rp.get("currency", "INR"), "justification": f"pricing_intel: {rp.get('source')}"}
                    data["pricing"] = pricing
                except Exception:
                    pass
            data["source"] = "deterministic_fallback"
            _memory_cache[key] = {**data, "_ts": time.time()}
            _save_to_disk(key, data)
            _metrics["success"] += 1
            return data

        # Build prompt
        prompt = (
            f"You are a concise market intelligence assistant for handcrafted goods.\n"
            f"Craft: {craft_type}\nRegion: {region}\nMaterials: {', '.join(materials)}\n"
            "Return valid JSON with keys: pricing (min_price,max_price,currency,justification), trends (array), fusion_ideas (array), seasonal_opportunities (array)."
        )

        start = time.time()
        try:
            async with API_SEMAPHORE:
                raw = await self._call_gemini_async(prompt)
            latency = time.time() - start
            _metrics["latencies"].append(latency)
            if len(_metrics["latencies"]) > 1000:
                _metrics["latencies"] = _metrics["latencies"][-1000:]

            parsed = _safe_parse_json_block(raw) or {}
            out: Dict[str, Any] = {}

            if parsed:
                out["pricing"] = parsed.get("pricing") or parsed.get("price") or _deterministic_fallback(craft_type, materials, region)["pricing"]
                out["trends"] = parsed.get("trends") or parsed.get("trend") or []
                out["fusion_ideas"] = parsed.get("fusion_ideas") or parsed.get("fusion") or []
                out["seasonal_opportunities"] = parsed.get("seasonal_opportunities") or parsed.get("seasonal") or []
            else:
                out = _deterministic_fallback(craft_type, materials, region)

            # ensure pricing shape
            pr = out.get("pricing") or {}
            if not isinstance(pr, dict) or ("min_price" not in pr and "max_price" not in pr):
                mp = pr.get("min") or pr.get("low") or pr.get("min_price")
                Mx = pr.get("max") or pr.get("high") or pr.get("max_price")
                if mp is not None and Mx is not None:
                    out["pricing"] = {"min_price": float(mp), "max_price": float(Mx), "currency": pr.get("currency", "INR"), "justification": pr.get("justification", "")}
                else:
                    out["pricing"] = _deterministic_fallback(craft_type, materials, region)["pricing"]

            out["trends"] = out.get("trends") or []
            out["fusion_ideas"] = out.get("fusion_ideas") or []
            out["seasonal_opportunities"] = out.get("seasonal_opportunities") or []
            out["source"] = "gemini" if self._client_ready else "deterministic"

            _memory_cache[key] = {**out, "_ts": time.time()}
            try:
                _save_to_disk(key, out)
            except Exception:
                logger.exception("Failed to save market cache to disk")
            _metrics["success"] += 1
            return out
        except Exception as e:
            logger.exception("market_intelligence.analyze failed: %s", e)
            _metrics["failures"] += 1
            data = _deterministic_fallback(craft_type, materials, region)
            data["source"] = "error_fallback"
            _memory_cache[key] = {**data, "_ts": time.time()}
            try:
                _save_to_disk(key, data)
            except Exception:
                pass
            return data

    def metrics(self) -> Dict[str, Any]:
        avg_latency = (sum(_metrics["latencies"]) / len(_metrics["latencies"])) if _metrics["latencies"] else 0
        return {
            "calls": _metrics["calls"],
            "success": _metrics["success"],
            "failures": _metrics["failures"],
            "cache_hits_memory": _metrics["cache_hits_memory"],
            "cache_hits_disk": _metrics["cache_hits_disk"],
            "avg_latency": round(avg_latency, 3)
        }

# Convenience summarizer for Mentor/UI
def summarize_for_mentor(craft_meta: Dict[str, Any], country: str) -> Dict[str, Any]:
    """
    Produce concise bullets:
      {"preferences_summary": str, "dos": [...], "donts": [...], "price_sensitivity": "low|medium|high"}
    """
    try:
        candidates = [Path("app/data/configs/market_prefs.json"), Path("data/configs/market_prefs.json")]
        prefs = {}
        for p in candidates:
            if p.exists():
                try:
                    prefs = json.loads(p.read_text(encoding="utf-8"))
                    break
                except Exception:
                    continue
        if isinstance(prefs, dict):
            for k, v in prefs.items():
                if k.lower() == (country or "").lower():
                    return {
                        "preferences_summary": v.get("preferences_summary", ""),
                        "dos": v.get("dos", [])[:5],
                        "donts": v.get("donts", [])[:5],
                        "price_sensitivity": v.get("price_sensitivity", "medium")
                    }
        lower = (country or "").lower()
        if "germany" in lower:
            return {"preferences_summary": "Quality & provenance matter. Provide detailed specs.", "dos": ["Show materials", "Long descriptions"], "donts": ["Vague origin"], "price_sensitivity": "low"}
        if "united states" in lower or "usa" in lower:
            return {"preferences_summary": "Storytelling and sustainability perform well.", "dos": ["Highlight story", "Sustainability"], "donts": ["Ambiguous claims"], "price_sensitivity": "medium"}
        if "uae" in lower or "dubai" in lower:
            return {"preferences_summary": "Luxury finishes and bold accents perform well.", "dos": ["High-quality photos", "Premium finishes"], "donts": ["Cultural insensitivities"], "price_sensitivity": "high"}
    except Exception:
        logger.exception("summarize_for_mentor failed")
    return {"preferences_summary": "Emphasize craftsmanship, provenance, and clear specs.", "dos": ["Show origin & materials"], "donts": ["Cultural misrepresentation"], "price_sensitivity": "medium"}
