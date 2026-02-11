# app/api/pricing_intel.py
"""
Pricing Intelligence adapter.

Exports:
 - recommend_price(craft_type: str, condition: Optional[str]=None, materials: Optional[List[str]]=None, apply_trend: bool=False, currency: str="INR") -> Dict
 - analyze_pricing(craft_meta: Dict, market: str = "in") -> Dict  (backwards-compatible)

Return shape for recommend_price:
{
  "range": [min, max],
  "min": float,
  "max": float,
  "currency": str,
  "median": float,
  "source": "heuristic",
  "justification": str
}
"""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger("pricing_intel")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel("INFO")

ROOT = Path.cwd()
MARKET_DATA = ROOT / "app" / "data" / "market_data"
MOCK_SNAP = ROOT / "app" / "data" / "mock_market_snapshots"
PRICING_REF = MARKET_DATA / "pricing_reference.json"

_BASE_BANDS = {
    "pottery": (15.0, 120.0),
    "textile": (20.0, 200.0),
    "woodwork": (40.0, 300.0),
    "jewelry": (50.0, 500.0),
    "painting": (30.0, 400.0),
    "basketry": (10.0, 90.0),
    "default": (12.0, 100.0)
}

_MATERIAL_PREMIUM = {
    "silk": 1.5,
    "zari": 1.4,
    "silver": 2.0,
    "gold": 3.0,
    "cotton": 1.0,
    "brass": 1.2,
    "clay": 0.9,
    "wood": 1.1
}

def _load_json(path: Path) -> Any:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None

def _estimate_by_craft_and_material(craft_type: str, materials: Optional[List[str]]) -> (float, float):
    ct = (craft_type or "").lower()
    band = _BASE_BANDS.get("default")
    for k, v in _BASE_BANDS.items():
        if k in ct:
            band = v
            break
    min_p, max_p = band
    multiplier = 1.0
    for m in (materials or []):
        m_l = (m or "").lower()
        for mat, prem in _MATERIAL_PREMIUM.items():
            if mat in m_l:
                multiplier = max(multiplier, prem)
    return round(min_p * multiplier, 2), round(max_p * multiplier, 2)

def recommend_price(craft_type: str, condition: Optional[str] = None, materials: Optional[List[str]] = None, apply_trend: bool = False, currency: str = "INR") -> Dict[str, Any]:
    """
    Deterministic heuristic to recommend price tiers.
    """
    try:
        min_p, max_p = _estimate_by_craft_and_material(craft_type or "default", materials or [])

        if condition:
            cond = (condition or "").lower()
            if any(k in cond for k in ("premium", "handloom", "handmade")):
                min_p *= 1.2
                max_p *= 1.25
            if any(k in cond for k in ("vintage", "antique")):
                min_p *= 1.4
                max_p *= 1.6

        if apply_trend:
            min_p *= 1.08
            max_p *= 1.12

        min_p = round(min_p, 2)
        max_p = round(max_p, 2)
        if max_p <= min_p:
            max_p = min_p + 1.0
        median = round((min_p + max_p) / 2.0, 2)
        justification = f"Heuristic for '{craft_type}' with materials {materials} and condition='{condition}'"
        return {
            "range": [min_p, max_p],
            "min": min_p,
            "max": max_p,
            "currency": currency,
            "median": median,
            "source": "heuristic",
            "justification": justification
        }
    except Exception:
        logger.exception("recommend_price failed")
        return {"range": [10.0, 100.0], "min": 10.0, "max": 100.0, "currency": currency, "median": 55.0, "source": "error_fallback", "justification": "Fallback pricing"}

def analyze_pricing(craft_meta: Dict[str, Any], market: str = "in") -> Dict[str, Any]:
    """
    Backwards-compatible function returning tidy economy/mid/premium tiers and currency.
    Uses mock snapshots if present, otherwise recommend_price fallback.
    """
    # 1) try market snapshot from app/data/mock_market_snapshots/<market>_market.json
    snapshot_file = MOCK_SNAP / f"{market}_market.json"
    snapshot = _load_json(snapshot_file) or {}

    competitor_prices: List[float] = []
    try:
        for k in ("sample_competitors", "competitors", "items"):
            items = snapshot.get(k) if isinstance(snapshot.get(k), list) else None
            if items:
                for it in items:
                    try:
                        p = float(it.get("price") or it.get("list_price") or 0)
                        if p > 0:
                            competitor_prices.append(p)
                    except Exception:
                        continue
                break
    except Exception:
        logger.exception("Failed to parse snapshot")

    currency = snapshot.get("currency") or "USD"

    if competitor_prices:
        median = sorted(competitor_prices)[len(competitor_prices)//2]
        economy = round(max(1, median * 0.6), 2)
        mid = round(max(1, median), 2)
        premium = round(max(1, median * 1.8), 2)
        rationale = [f"Median of {len(competitor_prices)} competitors: {median} {currency}"]
    else:
        # fallback to recommend_price
        craft_type = craft_meta.get("craft_type") or craft_meta.get("type") or "default"
        materials = craft_meta.get("materials") or []
        rp = recommend_price(craft_type, condition=None, materials=materials, apply_trend=False, currency=currency)
        # map to economy/mid/premium from min/median/max
        economy = rp.get("min", rp.get("range", [15])[0])
        mid = rp.get("median", (rp.get("min", 15) + rp.get("max", 120)) / 2)
        premium = rp.get("max", rp.get("range", [120])[-1])
        rationale = [f"Derived from pricing_intel.recommend_price ({rp.get('source')})"]

    return {
        "economy": round(float(economy), 2),
        "mid": round(float(mid), 2),
        "premium": round(float(premium), 2),
        "currency": currency,
        "rationale": rationale
    }

# Quick test
if __name__ == "__main__":
    print(recommend_price("Banarasi saree", condition="handloom premium", materials=["silk", "zari"], apply_trend=True, currency="INR"))
    print(analyze_pricing({"craft_type": "pottery", "materials": ["clay"]}, market="in"))
