# app/helpers/formatting_helper.py
"""
Formatting helper to create platform-specific payloads for exports.

Exposes:
- format_for_platform(title, story, description, platform="amazon", seo_keywords=None) -> dict/str

Returns a dict with fields appropriate for previews:
{
  "title": str,
  "bullets": [str,...],
  "long_description": str,
  "tags": [str,...],
  "platform": "<platform>"
}
"""

from typing import List, Dict, Any, Optional
import textwrap
import re

DEFAULT_CTA = "Buy now — support artisan livelihoods. Free shipping on first order!"

def _clean_text(s: str) -> str:
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s).strip()
    return s

def _sentences(text: str, max_sent=4) -> List[str]:
    if not text:
        return []
    # naive sentence split
    parts = [p.strip() for p in re.split(r"[.?!]\s+", text) if p.strip()]
    return parts[:max_sent]

def format_for_platform(title: str, story: str, description: str, platform: str = "amazon", seo_keywords: Optional[List[str]] = None) -> Dict[str, Any]:
    title = _clean_text(title)[:200]
    story = _clean_text(story)
    description = _clean_text(description)
    keywords = seo_keywords or []

    # amazon: title + 5 bullets + long description
    if platform.lower() == "amazon":
        bullets = _sentences(description or story, max_sent=5)
        # ensure bullets not too long
        bullets = [textwrap.shorten(b, width=140, placeholder="...") for b in bullets]
        long_desc = (story if len(story) > len(description) else description)[:1500]
        tags = list(dict.fromkeys([k.lower() for k in (keywords[:10] or [])]))
        payload = {
            "platform": "amazon",
            "title": title if title else (story[:100] + "..."),
            "bullets": bullets,
            "long_description": long_desc,
            "tags": tags,
            "cta": DEFAULT_CTA
        }
        return payload

    # etsy: short description + materials + care + tags
    if platform.lower() in ("etsy", "etsy_shop"):
        short = (description or story)[:350]
        materials = []
        # try to extract materials heuristically from description
        mats = re.findall(r"\b(cotton|silk|wool|wood|clay|ceramic|metal|brass|leather|jute)\b", (description + " " + story).lower())
        materials = list(dict.fromkeys(mats))[:6]
        tags = list(dict.fromkeys([k.lower() for k in (keywords[:13] or [])]))
        payload = {
            "platform": "etsy",
            "title": title[:140],
            "short_description": short,
            "materials": materials,
            "care_instructions": "Handle with care. Spot clean or gentle hand wash. Avoid prolonged sun exposure.",
            "tags": tags,
            "cta": DEFAULT_CTA
        }
        return payload

    # instagram: caption with hashtags + short story snippet
    if platform.lower() in ("instagram", "insta"):
        snippet = (story or description)[:220]
        tags = []
        for k in keywords[:6]:
            t = k.strip().replace(" ", "")
            if t:
                tags.append("#" + re.sub(r"[^0-9A-Za-z_#]", "", t))
        # ensure at least a couple of tags
        if not tags:
            tags = ["#handmade", "#crafts"]
        caption = f"{snippet}\n\n{DEFAULT_CTA}\n\n" + " ".join(tags)
        payload = {
            "platform": "instagram",
            "caption": caption,
            "hashtags": tags,
            "short_description": snippet
        }
        return payload

    # generic short export
    short = (description or story)[:300]
    payload = {
        "platform": platform,
        "title": title,
        "short_description": short,
        "keywords": keywords[:10]
    }
    return payload
