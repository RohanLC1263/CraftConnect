# app/ui/pages/mentor_page.py
"""
Mentor page for CraftConnect — final polished.

Integrates MentorAgent for conversational artisan coaching with:
- Regional language voice (if TTS configured)
- Pricing advice card
- Market summary bullets
- Export / download of generated audio & JSON

Defensive: works with a demo backup craft if session has none.
"""

from pathlib import Path
import json
import time
import logging
from typing import Any, Dict, List, Optional

import streamlit as st

from app.ui.components.header import render_header

logger = logging.getLogger("mentor_page")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

# Defensive imports
try:
    from app.api.mentor_agent import MentorAgent
except Exception:
    MentorAgent = None
    logger.exception("mentor_agent import failed - page will show fallback message")

try:
    from app.api.voice_synthesis import synthesize_text_to_file, tts_cache_path
    HAS_TTS = True
except Exception:
    synthesize_text_to_file = None
    tts_cache_path = None
    HAS_TTS = False

# Demo backup craft (one-click)
DEMO_BACKUP = Path("deployment/demo_backup/demo_banarasi_1.json")
EXPORT_DIR = Path("data/exports/mentor")
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def _save_json(obj: Any, filename: str) -> Optional[str]:
    try:
        p = EXPORT_DIR / filename
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False, indent=2)
        return str(p)
    except Exception:
        logger.exception("Failed to save json")
        return None


def _download_button_for_path(path: str, label: str = "Download"):
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        st.download_button(label, data=data, file_name=Path(path).name, mime="audio/mpeg")
    except Exception:
        st.error("Failed to create download button for file.")
        logger.exception("download button failed")


def page():
    # page config (safe call)
    try:
        st.set_page_config(page_title="Artisan Mentor", layout="wide")
    except Exception:
        pass

    render_header()
    st.title("🗣️ Conversational AI Mentor")
    st.write("Ask for pricing, marketplace guidance, cultural consultation, or request voice narration in regional languages.")

    # Ensure session_state craft list exists (one-click demo option)
    crafts: List[Dict[str, Any]] = st.session_state.get("craft_data_list", [])
    if not crafts:
        st.info("No analyzed crafts in session.")
        col1, col2 = st.columns([1, 1])
        with col1:
            if DEMO_BACKUP.exists() and st.button("Load demo craft (recommended)", key="load_demo_mentor"):
                try:
                    demo = json.load(open(DEMO_BACKUP, "r", encoding="utf-8"))
                    st.session_state["craft_data_list"] = [demo]
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to load demo backup: {e}")
        with col2:
            st.write("Or analyze a craft in the Upload & Analyze page.")
        return

    # craft selector
    opts = []
    for i, c in enumerate(crafts):
        cid = c.get("craft_id") or c.get("request_id") or f"craft_{i+1}"
        title = (c.get("content", {}).get("title") or c.get("content", {}).get("story") or "")[:60] or cid
        opts.append((cid, title))
    labels = [f"{i+1}. {t[1]}" for i, t in enumerate(opts)]
    sel = st.selectbox("Select craft (context used by the mentor)", options=list(range(len(labels))),
                       format_func=lambda i: labels[i], key="mentor_select")
    craft = crafts[sel]
    craft_id = craft.get("craft_id") or craft.get("request_id") or f"craft_{sel+1}"
    st.markdown(f"**Selected craft:** `{craft_id}`")

    # instantiate agent (defensive)
    agent = MentorAgent() if MentorAgent else None

    # Conversation UI
    left_col, right_col = st.columns([2, 1])

    with left_col:
        st.subheader("Ask the Mentor")
        query = st.text_area("Type your question (e.g., 'How should I price this saree for export to Germany?')",
                             height=120, key=f"mentor_query_{craft_id}")
        lang_choice = st.selectbox("Narration language (used when you request audio)",
                                   options=["en", "hi", "kn", "ta", "bn"], index=0, key=f"mentor_lang_{craft_id}")
        col_a, col_b = st.columns([1, 1])
        with col_a:
            ask_btn = st.button("Send to Mentor", key=f"ask_btn_{craft_id}")
        with col_b:
            voice_btn = st.button("Generate Narration", key=f"voice_btn_{craft_id}")

        # responses area
        if ask_btn and query:
            st.info("Processing...")
            if not agent:
                st.error("Mentor service unavailable. Check logs.")
            else:
                try:
                    res = agent.ask(query, craft_meta=craft)
                    _render_mentor_response(res, craft, agent)
                except Exception:
                    logger.exception("Mentor ask failed")
                    st.error("Mentor service failed. Check logs.")

        if voice_btn:
            narration_text = craft.get("content", {}).get("story") or craft.get("analysis", {}).get("craft_name") or craft.get("content", {}).get("title") or "A short heritage story."
            if agent:
                try:
                    story_res = agent.ask("please provide a short heritage story for narration", craft_meta=craft)
                    # prefer structured payload
                    if story_res.get("actions"):
                        for a in story_res["actions"]:
                            if a.get("type") == "story" and isinstance(a.get("payload"), dict):
                                narration_text = a["payload"].get("story") or narration_text
                                break
                    else:
                        narration_text = story_res.get("reply") or narration_text
                except Exception:
                    logger.exception("Agent story generation failed; using craft story")

            if HAS_TTS and synthesize_text_to_file:
                st.info("Synthesizing narration... (may take a few seconds)")
                try:
                    out = synthesize_text_to_file(narration_text, craft_id=craft_id, lang=lang_choice)
                    if out:
                        st.success("Audio ready.")
                        st.audio(out)
                        _download_button_for_path(out, label="Download narration (MP3)")
                    else:
                        st.warning("Audio generation returned nothing; showing narration text instead.")
                        st.write(narration_text)
                except Exception:
                    logger.exception("TTS failed")
                    st.error("TTS failed. See logs.")
            else:
                st.warning("TTS not configured. Showing narration text instead.")
                st.write(narration_text)

    # Right column: history + quick actions
    with right_col:
        st.subheader("Conversation & Quick Actions")
        history = agent.get_history() if agent else []
        if history:
            for item in reversed(history[-12:]):
                if "user" in item:
                    st.markdown(f"**You:** {item['user']}")
                if "assistant" in item:
                    st.markdown(f"**Mentor:** {item['assistant']}")
        else:
            st.info("No conversation yet. Ask a question to start.")

        st.markdown("---")
        if st.button("Export Conversation (JSON)", key=f"export_conv_{craft_id}"):
            conv = {"craft_id": craft_id, "history": history, "exported_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")}
            saved = _save_json(conv, f"{craft_id}_mentor_conv_{int(time.time())}.json")
            if saved:
                st.success(f"Saved to {saved}")
                with open(saved, "rb") as fh:
                    st.download_button("Download conversation JSON", fh.read(), file_name=Path(saved).name, mime="application/json")

        if st.button("Clear Mentor History", key=f"clear_hist_{craft_id}"):
            if agent:
                agent.reset_history()
            st.rerun()


def _render_mentor_response(res: Dict[str, Any], craft: Dict[str, Any], agent):
    """
    Render MentorAgent response. Expected:
    {"reply": str, "actions": [ {type:, payload:...} ], "meta": {...}}
    """
    reply = res.get("reply", "")
    actions = res.get("actions", []) or []

    st.markdown("### Mentor reply")
    st.write(reply)

    if not actions:
        return

    st.markdown("### Actions")
    for a in actions:
        t = a.get("type")
        payload = a.get("payload")
        if t == "pricing":
            _show_pricing_card(payload)
        elif t == "market_summary":
            _show_market_summary(payload)
        elif t == "play_audio":
            filep = payload.get("file") if isinstance(payload, dict) else None
            lang = payload.get("lang") if isinstance(payload, dict) else None
            if filep and Path(filep).exists():
                st.audio(filep)
                _download_button_for_path(filep, label=f"Download narration ({lang or 'audio'})")
            else:
                st.warning("Audio file not available.")
        elif t == "story":
            story = payload.get("story") if isinstance(payload, dict) else str(payload)
            st.markdown("**Generated story**")
            st.write(story)
            if HAS_TTS and synthesize_text_to_file:
                if st.button("Synthesize this story as audio"):
                    try:
                        out = synthesize_text_to_file(story, craft_id=craft.get("craft_id", "mentor"), lang=st.session_state.get(f"mentor_lang_{craft.get('craft_id','mentor')}", "en"))
                        if out:
                            st.success("Audio ready.")
                            st.audio(out)
                            _download_button_for_path(out, label="Download narration (MP3)")
                        else:
                            st.warning("Could not synthesize audio here.")
                    except Exception:
                        logger.exception("Story TTS failed")
                        st.error("Failed to synthesize story.")
        elif t == "cultural_advice":
            st.markdown("**Cultural / heritage advice**")
            st.write(payload or "See mentor reply for recommendations.")
        else:
            # Unknown action
            st.write(f"- Unknown action type: {t} — payload: {payload}")


def _show_pricing_card(payload: Dict[str, Any]):
    try:
        st.markdown("**Pricing recommendation**")
        p = payload or {}
        if "min" in p and "max" in p:
            minv = p.get("min")
            maxv = p.get("max")
            median = p.get("median") or round((minv + maxv) / 2, 2)
            currency = p.get("currency", "USD")
            st.write(f"Economy: `{minv} {currency}` | Mid: `{median} {currency}` | Premium: `{maxv} {currency}`")
            if p.get("justification"):
                st.caption(p.get("justification"))
            if st.button("Export pricing JSON"):
                fname = f"pricing_{int(time.time())}.json"
                saved = _save_json({"pricing": p, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ")}, fname)
                if saved:
                    st.success(f"Saved to {saved}")
                    with open(saved, "rb") as fh:
                        st.download_button("Download pricing JSON", fh.read(), file_name=Path(saved).name, mime="application/json")
        else:
            econ = p.get("economy") or p.get("min_price")
            mid = p.get("mid") or p.get("median")
            prem = p.get("premium") or p.get("max_price")
            currency = p.get("currency", "USD")
            st.write(f"Economy: `{econ} {currency}` | Mid: `{mid} {currency}` | Premium: `{prem} {currency}`")
            if p.get("rationale"):
                st.caption("Rationale: " + ("; ".join(p.get("rationale")) if isinstance(p.get("rationale"), (list, tuple)) else p.get("rationale")))
    except Exception:
        logger.exception("show_pricing_card failed")
        st.write(payload)


def _show_market_summary(payload: Dict[str, Any]):
    try:
        st.markdown("**Market summary**")
        country = payload.get("country") or payload.get("market") or "Target market"
        st.write(f"**{country}** — {payload.get('preferences_summary', '')}")
        dos = payload.get("dos") or []
        donts = payload.get("donts") or []
        if dos:
            st.write("**Do:**")
            for d in dos:
                st.write(f"- {d}")
        if donts:
            st.write("**Don't:**")
            for d in donts:
                st.write(f"- {d}")
        if payload.get("price_sensitivity"):
            st.caption(f"Price sensitivity: {payload.get('price_sensitivity')}")
    except Exception:
        logger.exception("show_market_summary failed")
        st.write(payload)


if __name__ == "__main__":
    page()
