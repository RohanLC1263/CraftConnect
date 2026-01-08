# app/ui/components/mentor_response_card.py
"""
Streamlit helper to render a MentorAgent response in a polished card.

This component shows:
 - Title/intent
 - Human-facing text (collapsible for long text)
 - Confidence badge (color + label)
 - Structured payload summary (pricing/listing/etc.)
 - Optional TTS audio player (if `tts` path provided)
 - Action buttons: Copy text, Download JSON, Trigger suggested action (via callback key)

Usage:
    from app.ui.components.mentor_response_card import show_mentor_card
    show_mentor_card(payload, idx=0)
"""

from __future__ import annotations

from typing import Dict, Any, Optional
import json
import logging
from pathlib import Path

import streamlit as st

logger = logging.getLogger("mentor_response_card")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)


def _render_confidence_badge(conf_badge: Optional[Dict[str, str]]):
    """
    Render a small colored badge for confidence.
    conf_badge: {"level": "high", "label": "High", "color": "#RRGGBB"}
    """
    if not conf_badge:
        return
    color = conf_badge.get("color", "#999999")
    label = conf_badge.get("label", "Med")
    st.markdown(
        f"<span style='display:inline-block;padding:6px 10px;border-radius:999px;background:{color};color:#fff;font-weight:600;font-size:0.9rem'>{label}</span>",
        unsafe_allow_html=True
    )


def _safe_download_button(obj: Any, filename: str, label: str = "Download JSON", key: Optional[str] = None):
    """
    Streamlit download wrapper that gracefully handles serialization errors.
    """
    try:
        data = json.dumps(obj, ensure_ascii=False, indent=2)
        st.download_button(label=label, data=data, file_name=filename, mime="application/json", key=key)
    except Exception:
        logger.exception("Failed to create download button")
        st.button(label + " (failed)", disabled=True)


def _render_structured(structured: Dict[str, Any]):
    """
    Display intent-specific structured information in a readable way.
    Keep it concise for judges — show key fields only.
    """
    if not structured:
        return
    # Common cases: pricing, title/listing, tactics, authenticity
    if "pricing" in structured:
        p = structured["pricing"]
        minp = p.get("min_price")
        maxp = p.get("max_price")
        cur = p.get("currency") or p.get("currency_code") or "INR"
        justification = p.get("justification", "")
        st.markdown("**Pricing (suggested)**")
        st.write(f"{minp} — {maxp} {cur}")
        if justification:
            st.caption(justification)
        return

    if "title" in structured or "short_description" in structured:
        st.markdown("**Listing (preview)**")
        title = structured.get("title")
        short = structured.get("short_description")
        if title:
            st.write(f"**{title}**")
        if short:
            st.write(short)
        if structured.get("tags"):
            st.caption("Tags: " + ", ".join(structured.get("tags", [])[:6]))
        return

    if "authenticity_score" in structured:
        st.markdown("**Authenticity**")
        st.write(f"Score: {structured.get('authenticity_score')} / 100")
        if structured.get("evidence_needed"):
            st.write("Evidence needed: " + ", ".join(structured.get("evidence_needed", [])[:5]))
        if structured.get("improvement_suggestions"):
            st.write("Suggestions:")
            for s in structured.get("improvement_suggestions", [])[:3]:
                st.write("- " + s)
        return

    if "tactics" in structured or "quick_actions" in structured:
        st.markdown("**Marketing plan (high level)**")
        for t in structured.get("tactics", [])[:5]:
            st.write("- " + t)
        if structured.get("quick_actions"):
            st.caption("Quick actions: " + ", ".join(structured.get("quick_actions", [])[:4]))
        return

    # Fallback: show JSON preview (collapsed)
    with st.expander("Structured data (JSON)", expanded=False):
        st.json(structured)


def show_mentor_card(payload: Dict[str, Any], idx: int = 0, allow_download: bool = True):
    """
    Render a single mentor response payload.

    payload example:
      {
        "text": "Short advice ...",
        "intent": "pricing",
        "structured": {...},
        "confidence": 0.85,
        "confidence_badge": {"level":"high","label":"High","color":"#1E7A1E"},
        "tts": "/abs/path.mp3",
        "actions": {"type": "...", "payload": {...}},
        "meta": {...}
      }
    """
    if not isinstance(payload, dict):
        st.warning("No mentor response to display")
        return

    # Main card container (use st.container for isolation)
    container = st.container()
    with container:
        # Top row: intent + confidence
        cols = st.columns([0.9, 0.35, 0.35])
        with cols[0]:
            intent = payload.get("intent", "mentor").title()
            st.markdown(f"### {intent} advice")
        with cols[1]:
            _render_confidence_badge(payload.get("confidence_badge") or {"label": str(round(payload.get("confidence", 0), 2)), "color": "#666"})
        with cols[2]:
            # Actions: copy text, download JSON
            if st.button("📋 Copy text", key=f"copy_txt_{idx}"):
                # Streamlit can't access clipboard directly reliably; show the text in a short text area for manual copy
                st.text_area("Copy the text below:", value=payload.get("text", ""), height=120, key=f"copy_area_{idx}")
            if allow_download:
                _safe_download_button(payload, filename=f"mentor_response_{idx}.json", label="⬇️ Download JSON", key=f"dl_{idx}")

        # Body: human text (collapsible if long)
        text = payload.get("text", "") or ""
        if len(text) > 600:
            with st.expander("Advice (expand)"):
                st.write(text)
        else:
            st.write(text)

        # TTS playback (if available)
        tts_path = payload.get("tts")
        if tts_path:
            try:
                # If path points to a file, stream it; st.audio accepts path or bytes
                p = Path(tts_path)
                if p.exists():
                    st.audio(str(p), format="audio/mp3")
                else:
                    # Might be an URL or stream; attempt to pass as-is
                    st.audio(tts_path)
            except Exception:
                logger.exception("Failed to render TTS audio")

        # Structured summary / details
        _render_structured(payload.get("structured", {}))

        # Action buttons area (suggested follow-ups)
        actions = payload.get("actions")
        if actions:
            st.markdown("**Suggested actions**")
            typ = actions.get("type") if isinstance(actions, dict) else None
            if typ:
                # Minimal baked actions: show button and display payload when clicked
                if st.button(f"Run: {typ}", key=f"action_{idx}"):
                    # For demo, simply show payload JSON and an acknowledgement
                    st.success(f"Action '{typ}' triggered (demo). See payload below.")
                    with st.expander("Action payload"):
                        st.json(actions.get("payload", {}))

        # Footer meta (collapse)
        meta = payload.get("meta")
        if meta:
            with st.expander("Meta information", expanded=False):
                st.json(meta)
