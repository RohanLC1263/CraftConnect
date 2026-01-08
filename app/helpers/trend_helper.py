# app/helpers/trend_helper.py
"""
Trend helper: loads mock trend JSON and market preference JSON.

Expected files:
 - app/data/configs/trends.json
 - app/data/configs/market_prefs.json

Defensive loaders and small query helpers.
"""

from pathlib import Path
import json
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "data" / "configs"
TRENDS_FILE = CONFIG_DIR / "trends.json"
MARKET_PREFS_FILE = CONFIG_DIR / "market_prefs.json"

def _safe_load_json(p: Path) -> Optional[Any]:
    if not p.exists():
        logger.debug("trend_helper: missing %s", p)
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        logger.warning("trend_helper: failed to parse %s: %s", p, e)
        return None

def load_trends() -> List[Dict[str,Any]]:
    data = _safe_load_json(TRENDS_FILE)
    if not isinstance(data, list):
        # fallback minimal trends
        return [
            {"id": "eco", "title": "Sustainable Materials", "summary": "Growing demand for eco-friendly, low-impact materials and dyes.", "tags": ["sustainable","eco","materials"], "sample_applications": ["organic-dyed textiles","upcycled homeware"], "source": "MockTrendDB"},
            {"id": "fusion", "title": "Design Fusion", "summary": "Traditional patterns reinterpreted into modern lifestyle products.", "tags": ["fusion","design","modern"], "sample_applications": ["patterned lamps","fusion-fashion"], "source": "MockTrendDB"},
            {"id": "handloom", "title": "Handloom Revival", "summary": "Increased interest in artisanal handloom and provenance-backed goods.", "tags": ["handloom","provenance"], "sample_applications": ["limited-run scarves","heritage upholstery"], "source": "MockTrendDB"},
        ]
    return data

def get_trends(category: Optional[str] = None, limit: int = 3) -> List[Dict[str,Any]]:
    trends = load_trends()
    if category:
        cat = category.lower()
        filtered = [t for t in trends if cat in (",".join(t.get("tags", [])).lower() or "") or cat in t.get("title","").lower()]
        return filtered[:limit] if filtered else trends[:limit]
    return trends[:limit]

def search_trends_by_tag(tag: str, limit: int = 5) -> List[Dict[str,Any]]:
    if not tag:
        return []
    trends = load_trends()
    tag_l = tag.lower()
    found = [t for t in trends if tag_l in ",".join(t.get("tags", [])).lower() or tag_l in t.get("title","").lower()]
    return found[:limit]

def load_market_prefs() -> Dict[str,Any]:
    data = _safe_load_json(MARKET_PREFS_FILE)
    if not isinstance(data, dict):
        # fallback small set
        return {
            "Germany": {"country": "Germany", "preferences_summary": "Customers value quality, clear origin, minimalist presentation.", "colors": ["#f5f5f5","#2b2b2b","#e6a95c"], "sensitivities": ["avoid religious motifs in commercial listing"], "pricing_note": "Moderate to premium price bands preferred."},
            "United States": {"country": "United States", "preferences_summary": "Eclectic tastes; storytelling and provenance perform well.", "colors": ["#ffffff","#007acc","#ff7f50"], "sensitivities": ["environmental claims require provenance"], "pricing_note": "Wide range; emphasize uniqueness for premium pricing."},
            "UAE": {"country": "UAE", "preferences_summary": "Preference for luxury finish and bold accents; color & ornament important.", "colors": ["#000000","#d4af37","#c41e3a"], "sensitivities": ["avoid cultural appropriation"], "pricing_note": "Premium pricing acceptable with high-quality finishes."}
        }
    return data

def get_market_pref(country: str) -> Dict[str,Any]:
    prefs = load_market_prefs()
    if not country:
        return {}
    # case-insensitive lookup
    for k,v in prefs.items():
        if k.lower() == country.lower():
            return v
    # try partial matches
    for k,v in prefs.items():
        if country.lower() in k.lower():
            return v
    # fallback first entry
    if prefs:
        first_key = next(iter(prefs.keys()))
        return prefs[first_key]
    return {}
