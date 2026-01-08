"""
app/helpers/pricing_helper.py

Robust pricing helper (demo/hackathon-ready)

- Loads base ranges from data/configs/pricing_ranges.json (if present)
- Applies trend adjustments from data/market_data/price_trends.csv (best-effort)
- Provides synchronous recommend_price(...) and async recommend_price_async(...)
- Deterministic fallbacks when data missing
"""
from __future__ import annotations

import json
import math
import logging
import time
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional

# optional pandas import for more robust CSV handling
try:
    import pandas as pd  # type: ignore
    PANDAS_AVAILABLE = True
except Exception:
    pd = None
    PANDAS_AVAILABLE = False

logger = logging.getLogger("pricing_helper")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel("INFO")

# Resolve repository root robustly: two levels up from this file
ROOT = Path(__file__).resolve().parents[2] if Path(__file__).resolve().parts else Path.cwd()
CONFIG_DIR = ROOT / "data" / "configs"
PRICING_PATH = CONFIG_DIR / "pricing_ranges.json"
PRICE_TRENDS_CSV = ROOT / "data" / "market_data" / "price_trends.csv"

# defaults
DEFAULT_RANGES = {
    "pottery": {"low": 10.0, "median": 25.0, "high": 60.0, "currency": "INR"},
    "textiles": {"low": 15.0, "median": 40.0, "high": 120.0, "currency": "INR"},
    "woodwork": {"low": 30.0, "median": 80.0, "high": 250.0, "currency": "INR"},
}

TREND_CAP = 0.20
MIN_CONFIDENCE = 0.10
MAX_CONFIDENCE = 0.95

@lru_cache(maxsize=128)
def _load_pricing_db() -> Dict[str, Dict[str, Any]]:
    """
    Load pricing DB if present; normalize keys to lowercase.
    """
    try:
        if PRICING_PATH.exists():
            raw = PRICING_PATH.read_text(encoding="utf-8")
            data = json.loads(raw)
            return {k.lower(): v for k, v in data.items()}
    except Exception as e:
        logger.warning("pricing_helper: failed to load %s: %s", PRICING_PATH, e)
    return {k.lower(): v for k, v in DEFAULT_RANGES.items()}

def _round_price(x: float) -> float:
    if x >= 1000:
        return round(x, -1)
    if x >= 100:
        return round(x, 1)
    return round(x, 2)

def _safe_parse_trends_csv() -> Dict[str, float]:
    """
    Return mapping craft_type_lower -> trend_fraction (e.g., 0.05).
    Best-effort: uses pandas if available, otherwise csv module logic.
    """
    out: Dict[str, float] = {}
    try:
        if not PRICE_TRENDS_CSV.exists():
            return out
        if PANDAS_AVAILABLE:
            df = pd.read_csv(PRICE_TRENDS_CSV)
            # heuristics to find columns
            cols = [c.lower() for c in df.columns]
            price_col = next((c for c in df.columns if c.lower() in ("price", "value", "avg_price")), None)
            craft_col = next((c for c in df.columns if c.lower() in ("craft_type", "type", "category", "craft")), None)
            if not price_col or not craft_col:
                return out
            for craft, g in df.groupby(craft_col):
                vals = g[price_col].dropna().astype(float).tolist()
                if not vals:
                    continue
                short = vals[-30:] if len(vals) >= 30 else vals
                mean_short = sum(short) / len(short)
                mean_long = sum(vals) / len(vals)
                if mean_long:
                    out[str(craft).strip().lower()] = float((mean_short - mean_long) / mean_long)
        else:
            import csv
            with open(PRICE_TRENDS_CSV, newline='', encoding='utf-8') as fh:
                reader = csv.DictReader(fh)
                rows_by_type = {}
                for r in reader:
                    typ = None
                    for c in ("craft_type", "type", "category", "craft"):
                        if c in r and r[c]:
                            typ = r[c].strip().lower()
                            break
                    price = None
                    for c in ("price", "value", "avg_price"):
                        if c in r and r[c]:
                            try:
                                price = float(r[c])
                                break
                            except Exception:
                                continue
                    if typ and price is not None:
                        rows_by_type.setdefault(typ, []).append(price)
                for k, vals in rows_by_type.items():
                    if not vals:
                        continue
                    last30 = vals[-30:] if len(vals) >= 30 else vals
                    mean_short = sum(last30) / len(last30)
                    mean_long = sum(vals) / len(vals)
                    if mean_long:
                        out[k] = float((mean_short - mean_long) / mean_long)
    except Exception as e:
        logger.warning("pricing_helper: parsing trends failed: %s", e)
    return out

_TREND_INDEX: Optional[Dict[str, float]] = None
def _get_trend_index() -> Dict[str, float]:
    global _TREND_INDEX
    if _TREND_INDEX is None:
        _TREND_INDEX = _safe_parse_trends_csv()
    return _TREND_INDEX or {}

def _find_entry_for_craft(db: Dict[str, Dict[str, Any]], craft_type: str) -> Optional[Dict[str, Any]]:
    k = (craft_type or "").strip().lower()
    if not k:
        return None
    if k in db:
        return db[k]
    for key, v in db.items():
        if key and (key in k or k in key):
            return v
    return None

def _confidence_from_range(low: float, high: float, base: float, has_db: bool, has_trend: bool) -> float:
    try:
        width = max(1.0, high - low)
        rel = min(1.0, (base / width)) if width else 0.0
        conf = 0.4 * rel
        if has_db:
            conf += 0.2
        if has_trend:
            conf += 0.1
        conf = max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, conf))
        return round(conf, 2)
    except Exception:
        return 0.4

def _default_result() -> Dict[str, Any]:
    med = 50.0
    return {
        "range": (10.0, 200.0),
        "median": med,
        "currency": "INR",
        "adjustments": {},
        "confidence": 0.3,
        "source": "default",
        "debug": {}
    }

def recommend_price(craft_type: str, condition: Optional[str] = None, apply_trend: bool = True) -> Dict[str, Any]:
    """
    Synchronous pricing recommender.
    Returns structure:
    {
      "range": (low, high),
      "median": float,
      "currency": str,
      "adjustments": {...},
      "confidence": float,
      "source": "...",
      "debug": {...}
    }
    """
    start = time.time()
    db = _load_pricing_db()
    entry = _find_entry_for_craft(db, craft_type or "")

    debug = {"craft_query": craft_type}
    if entry:
        try:
            low = float(entry.get("low", entry.get("min", 0.0)))
            median = float(entry.get("median", (low + float(entry.get("high", low))) / 2.0))
            high = float(entry.get("high", entry.get("max", median)))
            currency = entry.get("currency", "INR")
            source = str(PRICING_PATH)
            has_db = True
        except Exception as e:
            logger.warning("pricing_helper: malformed entry for %s: %s", craft_type, e)
            low, median, high, currency, source, has_db = 10.0, 50.0, 200.0, "INR", "fallback", False
    else:
        low, median, high, currency, source, has_db = 10.0, 50.0, 200.0, "INR", "default", False

    # condition factor
    cond_adj = 1.0
    if condition:
        c = condition.lower()
        if "vintage" in c or "antique" in c:
            cond_adj = 1.25
        elif "used" in c:
            cond_adj = 0.9
        elif "damaged" in c or "poor" in c:
            cond_adj = 0.6

    low_adj = low * cond_adj
    median_adj = median * cond_adj
    high_adj = high * cond_adj
    adjustments = {"condition_adj": round(cond_adj, 3)}

    # trend application
    trend_index = _get_trend_index()
    applied_trend = 0.0
    trend_found = False
    key = (craft_type or "").strip().lower()
    if apply_trend and trend_index:
        # direct match or substring
        if key in trend_index:
            trend_found = True
            raw_trend = float(trend_index[key])
            applied_trend = max(-TREND_CAP, min(TREND_CAP, raw_trend))
        else:
            for tk, tv in trend_index.items():
                if tk and (tk in key or key in tk):
                    trend_found = True
                    raw_trend = float(tv)
                    applied_trend = max(-TREND_CAP, min(TREND_CAP, raw_trend))
                    break
        if trend_found:
            low_adj *= (1.0 + applied_trend)
            median_adj *= (1.0 + applied_trend)
            high_adj *= (1.0 + applied_trend)
            adjustments["trend_applied"] = round(applied_trend, 4)

    low_final = _round_price(max(0.01, low_adj))
    high_final = _round_price(max(low_final + 0.01, high_adj))
    median_final = _round_price(median_adj)
    confidence = _confidence_from_range(low_final, high_final, median_final, has_db, trend_found)
    elapsed = round(time.time() - start, 3)
    return {
        "range": (low_final, high_final),
        "median": median_final,
        "currency": currency,
        "adjustments": adjustments,
        "confidence": confidence,
        "source": source,
        "debug": {"elapsed_s": elapsed}
    }

# Async wrapper if callers prefer awaitable
async def recommend_price_async(craft_type: str, condition: Optional[str] = None, apply_trend: bool = True) -> Dict[str, Any]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, recommend_price, craft_type, condition, apply_trend)
