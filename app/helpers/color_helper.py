# app/helpers/color_helper.py
"""
Production-ready color helper for CraftConnect (Co-Creation Studio).

Features:
- Pillow-based dominant color extraction with deterministic resizing/quantize.
- Optional ColorThief high-quality extraction when installed.
- Returns per-color metadata: hex, rgb, proportion, label (vibrant|muted|dark|light), name.
- Utility: CSS gradient string generator and preview wrapper.
- Lightweight in-memory cache to reduce repeat computation per process.
- Defensive: works even if optional libraries are missing; logs failures gracefully.

Public API:
- get_dominant_colors(image_path: str, num_colors: int = 5) -> List[Dict]
- palette_to_css_gradient(palette: List[Dict], angle: int = 90) -> str
- get_palette_preview(image_path: str, num_colors: int = 5) -> Dict
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Tuple, Any, Optional
from collections import Counter
import logging
import math

from PIL import Image

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Optional high-quality palette extractor (not required)
try:
    from colorthief import ColorThief  # type: ignore
    HAS_COLORTHIEF = True
except Exception:
    HAS_COLORTHIEF = False

# More detailed color-name buckets for coarse naming
# (example representative RGBs; we use Euclidean distance to approximate)
_COLOR_NAME_BUCKETS: Dict[str, List[Tuple[int,int,int]]] = {
    "red": [(220,20,60), (178,34,34)],
    "orange": [(255,140,0), (255,165,0)],
    "yellow": [(255,215,0), (255,239,0)],
    "green": [(34,139,34), (0,128,0)],
    "teal": [(0,128,128), (32,178,170)],
    "blue": [(30,144,255), (0,0,255)],
    "indigo": [(75,0,130), (54,16,124)],
    "purple": [(128,0,128), (148,0,211)],
    "pink": [(255,20,147), (255,105,180)],
    "brown": [(139,69,19), (160,82,45)],
    "gray": [(128,128,128), (169,169,169)],
    "black": [(0,0,0)],
    "white": [(255,255,255)]
}

# Small in-memory cache (process-local)
_PALETTE_CACHE: Dict[str, Any] = {}

# --- Utility helpers ---
def _rgb_to_hex(rgb: Tuple[int,int,int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))

def _hex_to_rgb(h: str) -> Tuple[int,int,int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def _brightness(rgb: Tuple[int,int,int]) -> float:
    r, g, b = rgb
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0  # 0..1

def _is_vibrant(rgb: Tuple[int,int,int], threshold: int = 45) -> bool:
    r, g, b = rgb
    return (max(r, g, b) - min(r, g, b) > threshold) and max(r, g, b) > 120

def _euclidean_sq(a: Tuple[int,int,int], b: Tuple[int,int,int]) -> int:
    return (a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2

def _closest_color_name(rgb: Tuple[int,int,int]) -> str:
    best_name = "unknown"
    best_dist = float("inf")
    for name, examples in _COLOR_NAME_BUCKETS.items():
        for ex in examples:
            d = _euclidean_sq(rgb, ex)
            if d < best_dist:
                best_dist = d
                best_name = name
    return best_name

# --- Extraction helpers ---
def _quantize_with_pillow(img: Image.Image, num_colors: int) -> List[Tuple[Tuple[int,int,int], int]]:
    """
    Quantize via Pillow (adaptive palette). Returns list of (rgb, count) ordered by count desc.
    """
    # Convert to P mode with adaptive palette
    pal = img.convert("P", palette=Image.ADAPTIVE, colors=max(8, num_colors*2))
    color_counts = pal.getcolors(maxcolors=1_000_000) or []
    palette = pal.getpalette() or []
    results: List[Tuple[Tuple[int,int,int], int]] = []
    for count, idx in color_counts:
        i = idx * 3
        if i+2 < len(palette):
            rgb = (palette[i], palette[i+1], palette[i+2])
            results.append((rgb, count))
    results.sort(key=lambda x: x[1], reverse=True)
    return results[:num_colors]

def _extract_via_colorthief(path: Path, num_colors: int) -> List[Tuple[Tuple[int,int,int], int]]:
    """
    Use ColorThief (if available). ColorThief doesn't return counts, so we
    approximate weights by index (dominance).
    """
    try:
        ct = ColorThief(str(path))
        pal = ct.get_palette(color_count=max(8, num_colors))
        # approximate weights (higher dominance -> larger weight)
        results: List[Tuple[Tuple[int,int,int], int]] = []
        total_weights = sum(range(len(pal), 0, -1))
        for i, rgb in enumerate(pal[:num_colors]):
            weight = (len(pal) - i)
            results.append((tuple(rgb), weight))
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:num_colors]
    except Exception as e:
        logger.debug("colorthief extraction failed: %s", e)
        return []

# --- Public API ---
def get_dominant_colors(image_path: str, num_colors: int = 5) -> List[Dict[str, Any]]:
    """
    Extract dominant colors from an image.

    Returns a list (<= num_colors) of dicts:
    {
      "hex": "#rrggbb",
      "rgb": [r,g,b],
      "name": "blue",
      "label": "vibrant"|"muted"|"dark"|"light",
      "proportion": 0.34
    }
    """
    try:
        p = Path(image_path)
        if not p.exists():
            logger.debug("get_dominant_colors: image not found %s", image_path)
            return []

        cache_key = f"{str(p.resolve())}|{num_colors}"
        if cache_key in _PALETTE_CACHE:
            return _PALETTE_CACHE[cache_key]

        with Image.open(p) as img:
            # normalize
            img = img.convert("RGBA")
            max_dim = 900
            if max(img.size) > max_dim:
                scale = max_dim / max(img.size)
                img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)

            # flatten alpha on white
            if img.mode == "RGBA":
                bg = Image.new("RGB", img.size, (255,255,255))
                bg.paste(img, mask=img.split()[-1])
                work = bg
            else:
                work = img.convert("RGB")

            # try high-quality colorthief first if available
            raw_colors: List[Tuple[Tuple[int,int,int], int]] = []
            if HAS_COLORTHIEF:
                try:
                    raw_colors = _extract_via_colorthief(p, num_colors)
                except Exception as e:
                    logger.debug("colorthief extraction error (fallback to pillow): %s", e)
                    raw_colors = []

            if not raw_colors:
                raw_colors = _quantize_with_pillow(work, num_colors)

            if not raw_colors:
                return []

            # compute proportions
            total = sum(count for _, count in raw_colors) or 1
            results: List[Dict[str, Any]] = []
            for rgb, count in raw_colors[:num_colors]:
                hexv = _rgb_to_hex(rgb)
                br = _brightness(rgb)
                if br < 0.2:
                    label = "dark"
                elif br > 0.85:
                    label = "light"
                else:
                    label = "vibrant" if _is_vibrant(rgb) else "muted"

                name = _closest_color_name(rgb)
                results.append({
                    "hex": hexv,
                    "rgb": [int(rgb[0]), int(rgb[1]), int(rgb[2])],
                    "name": name,
                    "label": label,
                    "proportion": round(count / total, 4)
                })

            # normalize proportions to sum to 1 (approx)
            s = sum(x["proportion"] for x in results) or 1.0
            for x in results:
                x["proportion"] = round(x["proportion"] / s, 4)

            _PALETTE_CACHE[cache_key] = results
            return results

    except Exception as e:
        logger.exception("get_dominant_colors failed: %s", e)
        return []

def palette_to_css_gradient(palette: List[Dict[str, Any]], angle: int = 90) -> str:
    """
    Convert a palette into a CSS linear-gradient string.

    Example:
        linear-gradient(90deg, #fff 0%, #abc 50%, #000 100%)
    """
    try:
        if not palette:
            return "linear-gradient(90deg, #ffffff 0%, #e6e6e6 100%)"
        n = len(palette)
        if n == 1:
            return f"linear-gradient({angle}deg, {palette[0]['hex']} 0%, {palette[0]['hex']} 100%)"
        stops = []
        for i, c in enumerate(palette):
            pos = int(round((i / (n - 1)) * 100)) if n > 1 else 0
            stops.append(f"{c['hex']} {pos}%")
        return f"linear-gradient({angle}deg, " + ", ".join(stops) + ")"
    except Exception as e:
        logger.exception("palette_to_css_gradient failed: %s", e)
        return "linear-gradient(90deg, #ffffff 0%, #e6e6e6 100%)"

def get_palette_preview(image_path: str, num_colors: int = 5) -> Dict[str, Any]:
    """
    Convenience wrapper returning {"palette": [...], "gradient": "linear-gradient(...)"}
    """
    pal = get_dominant_colors(image_path, num_colors=num_colors)
    grad = palette_to_css_gradient(pal)
    return {"palette": pal, "gradient": grad}
