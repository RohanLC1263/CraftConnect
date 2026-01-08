# app/helpers/seasonal_helper.py
"""
Seasonal helper: provides festival/season templates and deterministic seasonal suggestions.
If ContentGenerator is available it will call it for expanded variants.
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# minimal deterministic seasonal templates
_SEASONAL_TEMPLATES = {
    "Diwali": [
        "Introduce hand-painted tealight holders with gold-lacquer accents and traditional motifs.",
        "Design a gift set pairing a small handcrafted oil lamp with a printed story card about the artisan.",
        "Create festive fabric runners with metallic thread highlights suited for gift markets."
    ],
    "Christmas": [
        "Adapt motifs into small decorative ornaments with modern finishes (matte/gloss).",
        "Create limited-edition wrapped sets with sustainable packaging and holiday color palettes.",
        "Offer ornamentable textile panels that can be used as tree hangings or wall décor."
    ],
    "Eid": [
        "Design elegant serving trays and table pieces with subtle geometric patterns.",
        "Offer premium packaging and story cards emphasizing craftsmanship and gifting.",
        "Create textile gift wraps using traditional dyeing techniques with modern colorways."
    ],
    "Spring": [
        "Introduce pastel-dyed collections with floral reinterpretation of regional motifs.",
        "Offer seasonal cushions and throws with lighter-weight fabric blends."
    ]
}

def get_seasonal_templates() -> List[str]:
    return list(_SEASONAL_TEMPLATES.keys())

def generate_seasonal_variants(craft_name: str, festival: str, style_hint: Optional[str] = None, content_generator=None) -> List[str]:
    """
    Returns a list of 3 suggestions. If a content_generator with generate_content or specialized method is provided,
    attempts to call it to produce enriched variants; otherwise deterministic templates are returned.
    """
    festival = festival or ""
    craft_name_str = craft_name or "this craft"
    # try ContentGenerator if provided
    try:
        if content_generator and hasattr(content_generator, "generate_seasonal_variants"):
            # hypothetical method
            return content_generator.generate_seasonal_variants(craft_name_str, festival, style_hint=style_hint)
        if content_generator and hasattr(content_generator, "generate_content"):
            # use generate_content as fallback: craft a small prompt via deterministic wrapper
            vision = {"craft_name": craft_name_str}
            authenticity = {"score": 50}
            # we call generate_content to get story and then create variants deterministically
            import asyncio
            res = asyncio.get_event_loop().run_until_complete(content_generator.generate_content(vision, authenticity))
            story = res.get("story", "") if isinstance(res, dict) else ""
            # create variants using story slices (best-effort)
            variants = []
            base = f"For {craft_name_str} for {festival}"
            variants.append(base + ": create a limited edition gift set combining traditional motifs with seasonal colors.")
            variants.append(base + ": add a premium finish and packaged storytelling card for gifting.")
            variants.append(base + ": propose a modern product adaptation suitable for urban export markets.")
            return variants[:3]
    except Exception as e:
        logger.warning("seasonal_helper: content_generator call failed: %s", e)

    # deterministic fallback
    if festival in _SEASONAL_TEMPLATES:
        return _SEASONAL_TEMPLATES[festival][:3]
    # global fallback
    # create three simple variants
    return [
        f"Limited-edition {craft_name_str} in seasonal colors and premium packaging.",
        f"Compact gift-ready version of {craft_name_str} with a short cultural story card.",
        f"Collaborate with contemporary designers to reinterpret {craft_name_str} for modern interiors."
    ]
