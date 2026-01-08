# app/api/mentor_prompts.py
"""
Prompt templates and JSON-parsing helpers for the Conversational AI Mentor.

Responsibilities:
- Provide deterministic, well-structured prompt text for different mentor intents:
  pricing, listing (marketplace), cultural consultation, marketing guidance.
- Enforce a compact "JSON-only" response contract that Gemini (or other models)
  should follow for reliable parsing.
- Provide a robust `parse_model_json` helper that extracts a JSON object from
  model text even when the model emits surrounding prose or small formatting issues.

Usage:
    from app.api.mentor_prompts import pricing_prompt, listing_prompt, parse_model_json
    prompt = pricing_prompt(craft_meta, target_country="Germany", lang="en")
    # send prompt to model...
    parsed = parse_model_json(model_output_text)
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional

logger = logging.getLogger("mentor_prompts")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel("INFO")


# ---------------- System persona / contract ----------------
_SYSTEM_INSTRUCTION = (
    "You are CraftConnect Mentor — an expert artisan-business coach. "
    "You will respond in JSON only (no leading or trailing prose). "
    "Keep the human-facing 'text' field concise (<= 250 words). "
    "Always include an 'intent' string and a 'confidence' number between 0 and 1. "
    "Where applicable include a 'structured' key with subfields (see task prompts). "
    "If asked for a different language, produce 'text' in that language and set 'lang' accordingly."
)


def _wrap_prompt(task_instruction: str, lang: str = "en") -> str:
    """
    Compose the final prompt with system instruction and a task-specific instruction.
    """
    lang_hint = f"Language: {lang}." if lang else ""
    return f"{_SYSTEM_INSTRUCTION}\n{lang_hint}\n{task_instruction}\n\nRespond with valid JSON."


# ---------------- Prompt builders ----------------
def pricing_prompt(craft_meta: Dict[str, Any], target_country: str = "United States", lang: str = "en") -> str:
    """
    Build a pricing prompt.

    Returns a prompt instructing the model to output JSON:
    {
      "pricing": {"min_price": number, "max_price": number, "currency": "USD|INR|EUR", "justification":"..."},
      "text": "human-facing summary",
      "intent": "pricing",
      "confidence": 0.0
    }
    """
    name = craft_meta.get("name") or craft_meta.get("craft_type") or "this craft"
    ctype = craft_meta.get("craft_type", "handmade")
    materials = ", ".join(craft_meta.get("materials", []) or []) or "unspecified materials"
    labor = craft_meta.get("production_time_hours", "unknown")
    known_cost = craft_meta.get("cost_of_materials", None)

    task = (
        f"Task: Provide a recommended retail price range for '{name}' (type: {ctype}) "
        f"targeted at buyers in {target_country}. Return JSON with key 'pricing' and structure:\n\n"
        '{"pricing": {"min_price": number, "max_price": number, "currency": "USD|INR|EUR", '
        '"justification": "short text"}, "text": "human-facing summary", "intent":"pricing", "confidence": 0.0}\n\n'
        "Include three concise rationales (supply/cost/craftsmanship/market) inside the justification. "
        "If numerical values are not certain, provide reasonable approximations and explicitly note assumptions."
        f"\n\nCraft metadata: name: {name}; type: {ctype}; materials: {materials}; production_time_hours: {labor}; "
    )
    if known_cost is not None:
        task += f"known_cost_of_materials: {known_cost}. "
    task += "\nProvide currency appropriate to the target_country."
    return _wrap_prompt(task, lang=lang)


def listing_prompt(craft_meta: Dict[str, Any], marketplace: str = "Etsy", lang: str = "en") -> str:
    """
    Build a marketplace listing prompt.

    Returns JSON shape:
    {
      "text": "short description",
      "intent": "listing",
      "confidence": 0.0,
      "structured": {
        "title": "SEO-optimized title (max 140 chars)",
        "short_description": "150-char description",
        "tags": ["tag1","tag2"],
        "materials": [...],
        "suggested_price_range": [min,max,"currency"]
      }
    }
    """
    title_hint = craft_meta.get("name") or craft_meta.get("content", {}).get("title") or "Handmade item"
    craft_type = craft_meta.get("craft_type", "handmade")
    materials = ", ".join(craft_meta.get("materials", []) or []) or "unspecified materials"

    task = (
        f"Task: Create an optimized marketplace listing for {marketplace} for the craft '{title_hint}'.\n\n"
        "Return JSON only with keys: text, intent, confidence, structured.\n"
        "structured should contain: title (<=140 chars), short_description (<=150 chars), tags (3-8 suggested tags), "
        "materials (list), suggested_price_range [min, max, currency].\n\n"
        f"Craft context: type: {craft_type}; materials: {materials}.\n"
        "Also include 3 short SEO keywords in the 'tags' array that will improve discoverability."
    )
    return _wrap_prompt(task, lang=lang)


def culture_prompt(craft_meta: Dict[str, Any], lang: str = "en") -> str:
    """
    Build a cultural consultation prompt.

    Expected JSON:
      {
        "text":"short guidance",
        "intent":"culture_check",
        "confidence":0.0,
        "structured": {
           "authenticity_score": 0-100,
           "evidence_needed": ["photo_detail","maker_mark","stitching_closeup"],
           "improvement_suggestions": ["...","..."]
        }
      }
    """
    name = craft_meta.get("name") or "This craft"
    region = craft_meta.get("region") or craft_meta.get("origin") or "unspecified region"
    materials = ", ".join(craft_meta.get("materials", []) or []) or "unspecified materials"

    task = (
        f"Task: Evaluate the likely authenticity and cultural correctness of '{name}' associated with {region}. "
        "Provide an authenticity_score (0-100) and list specific evidence items a reviewer should request "
        "(photos, maker marks, stitch details, provenance documents). "
        "Also provide 3 actionable storytelling improvements to strengthen provenance claims without inventing facts.\n\n"
        f"Context: materials: {materials}; available metadata: {craft_meta}."
    )
    return _wrap_prompt(task, lang=lang)


def marketing_prompt(craft_meta: Dict[str, Any], goal: str = "increase online sales", lang: str = "en") -> str:
    """
    Generic mentor prompt for marketing strategies or co-creation ideas.

    Returns json: {text, intent, confidence, structured: {tactics: [...], quick_actions: [...], timeline: "..." } }
    """
    name = craft_meta.get("name") or "This craft"
    ctype = craft_meta.get("craft_type") or "handmade"

    task = (
        f"Task: As an artisan coach, recommend a concise marketing plan to {goal} for '{name}' (type: {ctype}). "
        "Return a JSON object with keys 'text', 'intent', 'confidence' and 'structured'. "
        "structured should include 'tactics' (3-6 bullet tactics), 'quick_actions' (3 immediate steps), and 'timeline' (short timeline in weeks)."
    )
    return _wrap_prompt(task, lang=lang)


# ---------------- Robust JSON extraction & parsing ----------------
def _first_brace_json_substring(text: str) -> Optional[str]:
    """
    Find a substring that starts with '{' and ends with the matching '}'.
    Walk from the first '{' and match braces. Returns substring or None.
    """
    if not text:
        return None
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def _cleanup_common_json_issues(s: str) -> str:
    """
    Apply conservative cleanup fixes for common model-emitted JSON issues:
      - Replace single quotes with double quotes when safe.
      - Remove trailing commas before } or ].
      - Remove non-printable characters.
      - Collapse repeated commas.
    This is intentionally conservative to avoid corrupting valid JSON.
    """
    if not isinstance(s, str):
        return s

    # Remove non-printable/control characters except common whitespace
    s = re.sub(r"[^\x09\x0A\x0D\x20-\x7E\u0900-\u097F\u0C80-\u0CFF]+", " ", s)

    # Replace smart single quotes with simple single quotes
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')

    # Heuristic: if it looks like JSON but uses single quotes for keys/strings, convert to double quotes
    # Only do this if braces/brackets count looks balanced to reduce risk.
    if s.count("{") and s.count("}") and s.count("'") > s.count('"'):
        try:
            # Very small heuristic: replace ': ' patterns where keys are quoted with single quotes
            s = re.sub(r"(?<=\{|,)\s*'([^']+)'\s*:", r'"\1":', s)
            # Replace remaining single-quoted string values with double quotes (non-greedy)
            s = re.sub(r":\s*'([^']*)'", r': "\1"', s)
        except Exception:
            pass

    # Remove trailing commas before } or ]
    s = re.sub(r",\s*(\}|\])", r"\1", s)

    # Remove duplicate commas ",," -> ","
    s = re.sub(r",\s*,", ",", s)

    # Strip surrounding text up to the first '{' and after the last matching '}' if easily detectable
    first = s.find("{")
    last = s.rfind("}")
    if first != -1 and last != -1 and last > first:
        s = s[first : last + 1]

    return s


def parse_model_json(text: str) -> Optional[Dict[str, Any]]:
    """
    Robustly attempt to parse JSON from model output `text`.

    Strategy (in order):
      1. Direct json.loads(text) attempt.
      2. Extract first {...} balanced substring and try json.loads on it.
      3. Apply conservative cleanup heuristics and try json.loads again.
      4. If still failing, return None.

    Returns:
      dict on success, None on failure.
    """
    if not text:
        return None

    # 1) direct parse
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    # 2) try to find first balanced {...} substring
    try:
        candidate = _first_brace_json_substring(text)
        if candidate:
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                # attempt conservative cleanup then parse
                cleaned = _cleanup_common_json_issues(candidate)
                try:
                    parsed = json.loads(cleaned)
                    if isinstance(parsed, dict):
                        return parsed
                except Exception:
                    pass
    except Exception:
        logger.debug("Error during brace-substring extraction", exc_info=True)

    # 3) apply cleanup to whole text and try parse
    try:
        cleaned_full = _cleanup_common_json_issues(text)
        candidate2 = _first_brace_json_substring(cleaned_full) or cleaned_full
        try:
            parsed = json.loads(candidate2)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            # last attempt: remove leading non-json and trailing non-json by regex
            braced = _first_brace_json_substring(candidate2)
            if braced:
                try:
                    parsed = json.loads(braced)
                    if isinstance(parsed, dict):
                        return parsed
                except Exception:
                    pass
    except Exception:
        logger.debug("Final cleanup parse attempts failed", exc_info=True)

    # give up
    logger.warning("parse_model_json: failed to parse model output to JSON. Sample start: %s", (text or "")[:240])
    return None


# ---------------- Convenience small helpers ----------------
def ensure_intent_in(parsed: Dict[str, Any], intent: str) -> Dict[str, Any]:
    """
    Ensure the parsed result contains the expected intent; if missing, set it.
    """
    if not isinstance(parsed, dict):
        parsed = {}
    if "intent" not in parsed or not parsed.get("intent"):
        parsed["intent"] = intent
    return parsed


# ---------------- Simple self-test helpers ----------------
if __name__ == "__main__":
    sample = '''
    Some explanation before.
    {
      "text": "Recommended price range provided.",
      "intent": "pricing",
      "confidence": 0.84,
      "pricing": {"min_price": 25.0, "max_price": 45.0, "currency": "USD", "justification":"Based on materials and time."}
    }
    Extra trailing prose.
    '''
    print("Parsing sample...")
    out = parse_model_json(sample)
    print("Parsed:", json.dumps(out, indent=2, ensure_ascii=False))
