# app/api/mentor_agent.py
"""
MentorAgent - production-polished wrapper for the Conversational AI Mentor.

Responsibilities:
- Maintain light in-memory session history (per-process)
- Provide ask(user_msg, craft_meta) -> dict containing:
    - reply (str): assistant text
    - actions (optional list): structured actions UI can perform, e.g. play audio, show pricing, show market bullets
- Integrates with:
    - pricing_intel.recommend_price / analyze_pricing
    - app.api.market_intelligence.MarketIntelligence (if available)
    - app.api.voice_synthesis.synthesize_text_to_file (if available)
    - app.api.content_generator.ContentGenerator (if available) for story generation
- Defensive/fallback behavior: when external services are absent, returns deterministic demo-friendly answers.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

logger = logging.getLogger("mentor_agent")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

# --- Defensive helper imports (use fallbacks if missing) ---
# Pricing helper
try:
    from app.api.pricing_intel import recommend_price, analyze_pricing  # recommend_price is preferred
except Exception:
    recommend_price = None
    analyze_pricing = None
    logger.info("pricing_intel not available; using internal fallback")

# Market intelligence wrapper
try:
    from app.api.market_intelligence import MarketIntelligence
    _HAS_MARKET_INTEL = True
except Exception:
    MarketIntelligence = None
    _HAS_MARKET_INTEL = False
    logger.info("market_intelligence not available; market summaries will use local helpers if present")

# Market analysis / country summarizer (simpler)
try:
    from app.helpers.market_analysis_helper import summarize_market_for_country
    _HAS_MARKET_SUMMARIZER = True
except Exception:
    summarize_market_for_country = None
    _HAS_MARKET_SUMMARIZER = False

# Voice synthesis adapter (sync wrapper)
try:
    from app.api.voice_synthesis import synthesize_text_to_file, tts_cache_path
    _HAS_TTS = True
except Exception:
    synthesize_text_to_file = None
    tts_cache_path = None
    _HAS_TTS = False
    logger.info("voice_synthesis not available; voice actions will fallback to note only")

# Content generator (for story generation)
try:
    from app.api.content_generator import ContentGenerator
    _HAS_CONTENT_GEN = True
except Exception:
    ContentGenerator = None
    _HAS_CONTENT_GEN = False
    logger.info("content_generator not available; story generation will be prompt-based fallback")

# DEMO_MODE - keep deterministic behavior if requested
import os
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() in ("1", "true", "yes")

# --- MentorAgent class ---
class MentorAgent:
    def __init__(self, model: Optional[str] = None):
        self.model = model
        self.history: List[Dict[str, str]] = []  # elements like {"user": "..."} or {"assistant": "..."}
        # lazy market intelligence client
        self._market_client = MarketIntelligence() if _HAS_MARKET_INTEL else None

    def system_prompt(self) -> str:
        return "You are an empathetic, practical artisan mentor. Provide short, actionable, and culturally respectful advice tailored to the craft and target market."

    # small helper: run async call synchronously (safe when no running loop)
    def _run_async(self, coro):
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop and loop.is_running():
            # Running inside an event loop (e.g., FastAPI). Can't run asyncio.run here.
            # The caller should call async methods directly. We'll attempt to create a task and wait briefly (best-effort)
            logger.warning("_run_async called inside running loop; returning None")
            return None
        else:
            return asyncio.run(coro)

    def _safe_recommend_price(self, craft_meta: Dict[str, Any]) -> Dict[str, Any]:
        """
        Return stable pricing dict:
        { "min": .., "max": .., "median": .., "currency": .., "source": .., "justification": .. }
        """
        try:
            craft_type = craft_meta.get("craft_type") or craft_meta.get("type") or craft_meta.get("category") or "Handmade"
            materials = craft_meta.get("materials") or craft_meta.get("material") or []
            # prefer recommend_price if available
            if recommend_price:
                try:
                    r = recommend_price(craft_type, condition=None, apply_trend=False)
                    # normalize expected shape; support older shapes
                    if "range" in r:
                        rng = r.get("range")
                        if isinstance(rng, (list, tuple)) and len(rng) >= 2:
                            minv, maxv = float(rng[0]), float(rng[1])
                        else:
                            minv = float(r.get("min") or r.get("low") or rng[0] if rng else 0)
                            maxv = float(r.get("max") or r.get("high") or rng[-1] if rng else minv)
                    else:
                        minv = float(r.get("min") or r.get("economy") or r.get("min_price", 0) or 0)
                        maxv = float(r.get("max") or r.get("premium") or r.get("max_price", minv) or minv)
                    median = float(r.get("median") or ((minv + maxv) / 2))
                    currency = r.get("currency") or r.get("currency_code") or "USD"
                    return {
                        "min": round(minv, 2),
                        "max": round(maxv, 2),
                        "median": round(median, 2),
                        "currency": currency,
                        "source": r.get("source") or "pricing_intel",
                        "justification": r.get("justification") or "; ".join(r.get("rationale", [])) if isinstance(r.get("rationale", []), (list,tuple)) else r.get("justification","")
                    }
                except Exception as e:
                    logger.exception("recommend_price call failed: %s", e)

            # fallback to analyze_pricing if present
            if analyze_pricing:
                try:
                    p = analyze_pricing(craft_meta, market=craft_meta.get("market","in"))
                    # normalize
                    econ = p.get("economy") or p.get("min_price") or p.get("min") or 15.0
                    mid = p.get("mid") or p.get("mid_price") or p.get("median") or ((econ*2) if econ else 50.0)
                    prem = p.get("premium") or p.get("max_price") or ((mid*2) if mid else 120.0)
                    currency = p.get("currency") or "USD"
                    return {
                        "min": round(float(econ), 2),
                        "max": round(float(prem), 2),
                        "median": round(float(mid), 2),
                        "currency": currency,
                        "source": "analyze_pricing",
                        "justification": "; ".join(p.get("rationale", [])) if isinstance(p.get("rationale", []), (list,tuple)) else p.get("rationale","")
                    }
                except Exception as e:
                    logger.exception("analyze_pricing failed: %s", e)

            # last-resort deterministic fallback
            # simple heuristics
            ctype = (craft_type or "").lower()
            low, high = 15.0, 120.0
            if "potter" in ctype or "pottery" in ctype:
                low, high = 15.0, 80.0
            elif "textile" in ctype or "saree" in ctype or "weave" in ctype:
                low, high = 20.0, 200.0
            elif "wood" in ctype:
                low, high = 40.0, 300.0
            if any("silk" in str(m).lower() for m in materials):
                low *= 1.5
                high *= 1.5
            return {"min": round(low,2), "max": round(high,2), "median": round((low+high)/2,2), "currency": "USD", "source":"fallback", "justification":"Demo fallback heuristics."}
        except Exception as e:
            logger.exception("_safe_recommend_price unexpected: %s", e)
            return {"min": 15.0, "max": 120.0, "median": 50.0, "currency":"USD", "source":"error_fallback", "justification":"Error during price computation"}

    def _safe_market_summary(self, country: str, craft_meta: Dict[str, Any]) -> Dict[str, Any]:
        """
        Return concise market bullets: preferences_summary, dos, donts, price_sensitivity.
        Prefer summarize_market_for_country helper, else try MarketIntelligence.summarize_for_mentor (if present), else fallback.
        """
        try:
            if _HAS_MARKET_SUMMARIZER and summarize_market_for_country:
                try:
                    return summarize_market_for_country(country, craft_meta)
                except Exception:
                    logger.exception("summarize_market_for_country failed")
            if self._market_client and hasattr(self._market_client, "analyze"):
                # try a light-weight analyze call and extract bullets
                try:
                    # run async analyze synchronously if possible
                    coro = self._market_client.analyze(craft_meta.get("craft_type",""), craft_meta.get("materials",[]), country)
                    res = self._run_async(coro)
                    if res:
                        return {
                            "preferences_summary": res.get("trends", [])[:3] if isinstance(res.get("trends", []), list) else [],
                            "dos": res.get("fusion_ideas", [])[:3] if isinstance(res.get("fusion_ideas", []), list) else [],
                            "donts": [],
                            "price_sensitivity": "medium",
                            "source": res.get("source")
                        }
                except Exception:
                    logger.exception("market_client analyze failed")
            # fallback static template
            return {
                "preferences_summary": "Emphasize provenance, high-quality photos and transparent shipping information.",
                "dos": ["Show artisan story", "Provide material & care details", "Highlight unique motifs"],
                "donts": ["Cultural misrepresentation", "Vague origin claims"],
                "price_sensitivity": "medium",
                "source": "fallback"
            }
        except Exception as e:
            logger.exception("_safe_market_summary failed: %s", e)
            return {"preferences_summary": "Unavailable", "dos": [], "donts": [], "price_sensitivity": "medium", "source": "error"}

    def ask(self, user_msg: str, craft_meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Main synchronous entrypoint for mentor queries.
        Returns:
            {"reply": str, "actions": [ {type:, payload:} ], "meta": {...}}
        """
        craft_meta = craft_meta or {}
        self.history.append({"user": user_msg, "ts": time.time()})
        user_lower = (user_msg or "").lower()
        actions: List[Dict[str, Any]] = []
        reply = ""
        try:
            # Intent: Pricing / price suggestion
            if any(k in user_lower for k in ("price", "pricing", "cost", "how much", "price this", "price for")):
                pricing = self._safe_recommend_price(craft_meta)
                reply = (
                    f"Suggested price tiers: Economy {pricing['min']} {pricing['currency']}, "
                    f"Mid {pricing['median']} {pricing['currency']}, Premium {pricing['max']} {pricing['currency']}. "
                    f"Reason: {pricing.get('justification') or pricing.get('source')}"
                )
                actions.append({"type": "pricing", "payload": pricing})
                self.history.append({"assistant": reply})
                return {"reply": reply, "actions": actions, "meta": {"intent": "pricing"}}

            # Intent: Listing / marketplace guidance
            if any(k in user_lower for k in ("etsy", "amazon", "shop", "listing", "marketplace", "how to list")):
                market = craft_meta.get("market") or "international"
                reply = (
                    "For a high-converting marketplace listing:\n"
                    "1) Title: include craft, region and primary material (e.g., 'Banarasi Silk Scarf - Varanasi Handloom - Silk').\n"
                    "2) First 100 chars: strong heritage hook + key spec (size/material).\n"
                    "3) Bullets: materials, dimensions, care, lead time, shipping.\n"
                    "4) Images: close-ups + context shot + product-in-use.\n"
                    "If you want, I can generate a platform-formatted description / SEO keywords — tell me the target platform."
                )
                self.history.append({"assistant": reply})
                return {"reply": reply, "actions": actions, "meta": {"intent": "listing", "market": market}}

            # Intent: Story / heritage description
            if any(k in user_lower for k in ("story", "heritage", "describe", "history", "background")):
                # If content generator present, delegate
                if _HAS_CONTENT_GEN and ContentGenerator:
                    try:
                        cg = ContentGenerator()
                        gen = cg.generate_content(craft_meta or {}, authenticity_score=int((craft_meta or {}).get("authenticity", {}).get("score", 80)))
                        # Support coroutine or synchronous
                        if asyncio.iscoroutine(gen):
                            content = self._run_async(gen) or {}
                        else:
                            content = gen or {}
                        story = content.get("story") or content.get("description")
                        if story:
                            reply = story
                            actions.append({"type": "story", "payload": content})
                            self.history.append({"assistant": reply})
                            return {"reply": reply, "actions": actions, "meta": {"intent":"story"}}
                    except Exception:
                        logger.exception("ContentGenerator generate_content failed; falling back to template")

                # Fallback deterministic story template
                name = craft_meta.get("name") or craft_meta.get("craft_name") or "This craft"
                region = craft_meta.get("region") or craft_meta.get("origin") or "its region"
                materials = craft_meta.get("materials") or craft_meta.get("material") or []
                mat_str = ", ".join(materials[:2]) if materials else "traditional materials"
                reply = (
                    f"{name} originates from {region}. Traditionally made using {mat_str}, "
                    "this craft is valued for its handwork, regional motifs, and cultural significance. "
                    "Consider including a short provenance note: where it was made, who made it, and a line about the technique."
                )
                self.history.append({"assistant": reply})
                actions.append({"type": "story", "payload": {"story": reply}})
                return {"reply": reply, "actions": actions, "meta": {"intent": "story_fallback"}}

            # Intent: Market / export guidance for country-specific advice
            if any(k in user_lower for k in ("market", "export", "country", "abroad", "international", "target country")):
                # try to get country from user message
                country = None
                for country_candidate in ("United States", "Germany", "UAE", "India", "France", "United Kingdom"):
                    if country_candidate.lower() in user_lower:
                        country = country_candidate
                        break
                if not country:
                    country = craft_meta.get("target_country") or "United States"
                summary = self._safe_market_summary(country, craft_meta)
                reply = (
                    f"Market snapshot for {country}: {summary.get('preferences_summary')}. "
                    f"Dos: {', '.join(summary.get('dos',[])[:3])}. "
                    f"Don'ts: {', '.join(summary.get('donts',[])[:3])}."
                )
                actions.append({"type": "market_summary", "payload": {"country": country, **summary}})
                self.history.append({"assistant": reply})
                return {"reply": reply, "actions": actions, "meta": {"intent": "market"}}

            # Intent: Voice narration / generate audio
            if any(k in user_lower for k in ("narrate", "voice", "audio", "tell the story", "voiceover")):
                # craft a short story text first (either content generator or fallback)
                if _HAS_CONTENT_GEN and ContentGenerator:
                    try:
                        cg = ContentGenerator()
                        gen = cg.generate_content(craft_meta or {}, authenticity_score=int((craft_meta or {}).get("authenticity", {}).get("score", 80)))
                        content = self._run_async(gen) if asyncio.iscoroutine(gen) else gen
                        text_to_speak = content.get("short_story") or content.get("story") or content.get("description", "")
                    except Exception:
                        text_to_speak = craft_meta.get("content", {}).get("story") or craft_meta.get("content", {}).get("title") or "A short heritage story."
                else:
                    text_to_speak = craft_meta.get("content", {}).get("story") or craft_meta.get("content", {}).get("title") or "A short heritage story about the craft."

                # pick language code if user requested
                lang = "en"
                for code in ("hi", "kn", "ta", "bn", "mr", "te"):
                    if f" {code} " in user_lower or f" {code}." in user_lower or f" in {code}" in user_lower:
                        lang = code
                        break
                # also accept named languages
                if "hindi" in user_lower:
                    lang = "hi"
                if "kannada" in user_lower:
                    lang = "kn"
                if "tamil" in user_lower:
                    lang = "ta"
                if "bengali" in user_lower or "bangla" in user_lower:
                    lang = "bn"

                # try to synthesize synchronously
                audio_path = None
                if _HAS_TTS and synthesize_text_to_file:
                    try:
                        audio_path = synthesize_text_to_file(text_to_speak, craft_id=craft_meta.get("craft_id","auto"), lang=lang)
                        if audio_path:
                            reply = f"Generated voice narration ({lang}). Playable file ready."
                            actions.append({"type": "play_audio", "payload": {"file": audio_path, "lang": lang}})
                            self.history.append({"assistant": reply})
                            return {"reply": reply, "actions": actions, "meta": {"intent": "voice", "lang": lang}}
                        else:
                            reply = "Couldn't synthesize audio (TTS unavailable or called inside an event loop). I can provide the text for manual recording."
                            self.history.append({"assistant": reply})
                            return {"reply": reply, "actions": actions, "meta": {"intent": "voice_failed"}}
                    except Exception as e:
                        logger.exception("Voice synthesis failed: %s", e)
                        reply = "Audio generation failed; here's the text you can use for narration."
                        self.history.append({"assistant": reply})
                        actions.append({"type": "story", "payload": {"story": text_to_speak}})
                        return {"reply": reply, "actions": actions, "meta": {"intent":"voice_error"}}
                else:
                    reply = "TTS not configured in this environment. I can provide the narration text for manual recording."
                    actions.append({"type":"story","payload":{"story": text_to_speak}})
                    self.history.append({"assistant": reply})
                    return {"reply": reply, "actions": actions, "meta": {"intent":"voice_no_tts"}}

            # Intent: Cultural consultation & accuracy verification
            if any(k in user_lower for k in ("accurate", "authentic", "cultural", "verify", "validate", "heritage accuracy")):
                # try to produce quick checks
                name = craft_meta.get("name") or craft_meta.get("craft_name") or "This craft"
                region = craft_meta.get("region") or craft_meta.get("origin") or "its region"
                materials = craft_meta.get("materials") or []
                reply = (
                    f"To validate cultural accuracy for {name}, I recommend: 1) Verify regional motifs with a local source or community elder, "
                    "2) Avoid using sacred/religious motifs for commercial products without permission, "
                    "3) Provide transparent provenance (village, artisan name, technique). "
                    "If you share the specific motif or a close photo, I can highlight potential sensitivities."
                )
                actions.append({"type": "cultural_advice", "payload": {"region": region, "materials": materials}})
                self.history.append({"assistant": reply})
                return {"reply": reply, "actions": actions, "meta": {"intent": "cultural_consult"}}

            # Default fallback: ask for clarifying info
            reply = (
                "Thanks — could you tell me (1) the craft type, (2) region of origin, and (3) whether you're targeting domestic or export markets? "
                "With that I can give targeted pricing, marketing, or listing advice."
            )
            self.history.append({"assistant": reply})
            return {"reply": reply, "actions": actions, "meta": {"intent": "clarify"}}

        except Exception as e:
            logger.exception("MentorAgent.ask failed: %s", e)
            reply = "Sorry, I encountered an error while processing your request."
            self.history.append({"assistant": reply})
            return {"reply": reply, "actions": actions, "meta": {"intent": "error"}}

    def get_history(self) -> List[Dict[str, Any]]:
        return list(self.history)

    def reset_history(self) -> None:
        self.history = []
