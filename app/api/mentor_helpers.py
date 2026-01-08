# app/api/mentor_helpers.py
"""
Small utilities used by the Conversational AI Mentor.

Purpose:
- Keep small, deterministic helpers separated from heavy logic.
- Provide consistent currency/price formatting, confidence -> badge mapping,
  locale/country normalization, and lightweight text localization hooks for fallbacks.

API (selected):
- format_currency(amount: float, currency: str, locale: str = "en") -> str
- price_range_to_display(min_p: float, max_p: float, currency: str = "INR") -> str
- confidence_badge(conf: float) -> Dict[str,str]  # {level, color, label}
- normalize_country(name: str) -> str
- safe_get_short(text: str, max_chars: int = 150) -> str

Notes:
- This module is intentionally small and dependency-free to avoid runtime issues
  during demos. It favors deterministic behavior and readable outputs that look
  polished in the UI.
"""

from __future__ import annotations

import math
import re
import logging
from typing import Dict, Optional

logger = logging.getLogger("mentor_helpers")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel("INFO")


# ---------------- Currency formatting ----------------
# Minimal currency symbol map (expand as needed)
_CURRENCY_SYMBOLS = {
    "INR": "₹",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "AED": "د.إ",
    "AUD": "A$",
    "CAD": "C$",
}

def _safe_currency_symbol(currency: str) -> str:
    if not currency:
        return ""
    cur = currency.upper().strip()
    return _CURRENCY_SYMBOLS.get(cur, cur + " ")


def format_currency(amount: float, currency: str = "INR", locale: str = "en") -> str:
    """
    Lightweight currency formatter.
    - Rounds amounts intelligently (no decimals for >1000 if whole).
    - Adds thousands separators for readability.
    """
    try:
        if amount is None:
            return ""
        cur = (currency or "INR").upper()
        symbol = _safe_currency_symbol(cur)
        # Choose rounding rules
        if amount >= 1000:
            amt = round(amount)
            s = f"{amt:,}"
        else:
            # show up to two decimal places sensibly
            amt = round(amount, 2)
            # remove .00 if integer
            if amt == int(amt):
                s = f"{int(amt):,}"
            else:
                s = f"{amt:,.2f}"
        # Prefer symbol prefix when known
        if symbol and len(symbol) <= 3 and not symbol.endswith(" "):
            return f"{symbol}{s}"
        else:
            return f"{s} {cur}"
    except Exception:
        logger.exception("format_currency failed")
        try:
            return f"{amount} {currency or ''}"
        except Exception:
            return str(amount)


def price_range_to_display(min_p: Optional[float], max_p: Optional[float], currency: str = "INR") -> str:
    """
    Nicely format a price range for UI presentation.
    Examples:
      price_range_to_display(20, 40, 'USD') -> '$20 - $40'
      price_range_to_display(25, None, 'INR') -> '₹25+'
    """
    try:
        if min_p is None and max_p is None:
            return "Price: —"
        if min_p is None:
            return f"Up to {format_currency(max_p, currency)}"
        if max_p is None:
            return f"{format_currency(min_p, currency)}+"
        # if nearly equal, show single value
        if math.isclose(min_p, max_p, rel_tol=1e-3):
            return format_currency((min_p + max_p) / 2.0, currency)
        return f"{format_currency(min_p, currency)} – {format_currency(max_p, currency)}"
    except Exception:
        logger.exception("price_range_to_display failed")
        return f"{min_p} - {max_p} {currency}"


# ---------------- Confidence mapping ----------------
def confidence_badge(conf: float) -> Dict[str, str]:
    """
    Map a confidence float (0..1) to a small badge representation:
      {
        "level": "low|medium|high",
        "label": "High confidence",
        "color": "#RRGGBB"
      }
    Colors chosen for readability in UI cards.
    """
    try:
        if conf is None:
            conf = 0.0
        c = float(conf)
    except Exception:
        c = 0.0

    if c >= 0.85:
        return {"level": "high", "label": "High", "color": "#1E7A1E"}  # green
    if c >= 0.6:
        return {"level": "medium", "label": "Medium", "color": "#E6A300"}  # amber
    if c >= 0.35:
        return {"level": "low", "label": "Low", "color": "#D9534F"}  # red-ish
    return {"level": "very_low", "label": "Very low", "color": "#9B2C2C"}


# ---------------- Normalization helpers ----------------
_COMMON_COUNTRY_ALIASES = {
    "us": "United States",
    "usa": "United States",
    "united states": "United States",
    "uk": "United Kingdom",
    "uae": "UAE",
    "india": "India",
    "germany": "Germany",
}

def normalize_country(name: Optional[str]) -> str:
    """
    Normalize common country name variations to a friendly canonical form.
    If unknown, title-case the input.
    """
    if not name:
        return ""
    s = name.strip().lower()
    if s in _COMMON_COUNTRY_ALIASES:
        return _COMMON_COUNTRY_ALIASES[s]
    return s.title()


# ---------------- Text helpers ----------------
def safe_get_short(text: Optional[str], max_chars: int = 150) -> str:
    """
    Return a cleaned, short version of text suitable for UI previews.
    - Trims whitespace, collapses newlines, and truncates gracefully.
    """
    if not text:
        return ""
    s = re.sub(r"\s+", " ", str(text)).strip()
    if len(s) <= max_chars:
        return s
    # try to cut at sentence boundary if available
    sentences = re.split(r'(?<=[.!?])\s+', s)
    if sentences and len(sentences[0]) <= max_chars:
        return sentences[0].strip()
    # otherwise cut and add ellipsis
    return s[: max(0, max_chars - 1)].rstrip() + "…"


# ---------------- Tiny localization hook ----------------
def localize_short(text: str, lang: str = "en") -> str:
    """
    Lightweight placeholder for localization. For production you may replace
    with a real translator or localized string bundles.
    For demo, this returns the original text unchanged.
    """
    # For demo-ready, we keep messages in the language received from model.
    return text


# ---------------- Self-test / quick checks ----------------
if __name__ == "__main__":
    print(format_currency(1250, "INR"))
    print(format_currency(19.95, "USD"))
    print(price_range_to_display(25, 45, "USD"))
    print(price_range_to_display(300, None, "INR"))
    print(confidence_badge(0.9))
    print(normalize_country("usa"))
    print(safe_get_short("This is a long sample sentence. It has multiple parts. We want a short preview.", 40))
