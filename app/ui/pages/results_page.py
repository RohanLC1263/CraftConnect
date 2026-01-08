# app/ui/pages/results_page.py
"""
Streamlit Results Page for CraftConnect — final polished.

Responsibilities:
- Render analysis results stored in session_state['craft_data_list'].
- Allow editing (title/story/price), play/download narration and generated assets.
- Trigger per-craft exports via ExportManager and present export previews.
- Robust to partial/legacy data shapes and missing components.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, Optional

import streamlit as st

from app.ui.components.header import render_header

import os
import requests


logger = logging.getLogger("results_page")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

FALLBACK_REPORT_DIR = Path("logs") / "fallback_reports"
FALLBACK_REPORT_DIR.mkdir(parents=True, exist_ok=True)


# -------------------------
# Small helpers
# -------------------------
def _write_report(craft_obj: Dict[str, Any], craft_id: str) -> str:
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    safe_id = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in str(craft_id))[:120]
    fname = FALLBACK_REPORT_DIR / f"{safe_id}_report_{ts}.json"
    with open(fname, "w", encoding="utf-8") as fh:
        json.dump(craft_obj, fh, ensure_ascii=False, indent=2)
    return str(fname)


def _attempt_play_fallback_audio(lang: str) -> bool:
    candidates = [
        Path(f"data/fallback_audio/{lang}_default.mp3"),
        Path(f"data/fallback_audio/{lang}__default.mp3"),
        Path("data/fallback_audio/en_default.mp3"),
        Path("data/fallback_audio/default.mp3"),
    ]
    for p in candidates:
        if p.exists():
            try:
                st.info("Playing fallback narration (TTS not available).")
                st.audio(str(p))
                return True
            except Exception:
                logger.exception("Failed to play fallback audio: %s", p)
                continue
    return False


def _download_if_path(label: str, p: Path) -> bool:
    try:
        if p.exists():
            with open(p, "rb") as fh:
                st.download_button(label=label, data=fh, file_name=p.name)
            return True
    except Exception:
        logger.exception("Couldn't prepare download for %s", p)
        st.write(f"Couldn't prepare download for {p}")
    return False


def _render_export_results(exports: Dict[str, Any], craft_key: str) -> None:
    """
    Render export results returned by ExportManager.export_all.
    Supports structured result {metadata, payloads, files} or legacy maps.
    """
    if not isinstance(exports, dict):
        st.write("Unexpected exports format:", exports)
        return

    # Modern structured export
    if any(k in exports for k in ("metadata", "payloads", "files")):
        meta = exports.get("metadata")
        if meta:
            st.markdown("**Export metadata**")
            try:
                st.json(meta)
            except Exception:
                st.write(meta)

        payloads = exports.get("payloads") or {}
        if payloads:
            st.markdown("**Platform payload previews**")
            for platform, payload in payloads.items():
                with st.expander(f"Preview: {platform}", expanded=False):
                    try:
                        st.json(payload)
                    except Exception:
                        st.write(payload)

        files = exports.get("files") or {}
        if files:
            st.markdown("**Files**")
            for key, pathinfo in files.items():
                # string path
                if isinstance(pathinfo, str):
                    p = Path(pathinfo)
                    if p.exists():
                        _download_if_path(f"Download {key}", p)
                    else:
                        st.write(f"{key}: file not found ({pathinfo})")
                # list of paths
                elif isinstance(pathinfo, list):
                    for i, v in enumerate(pathinfo):
                        p = Path(v)
                        if p.exists():
                            _download_if_path(f"Download {key} [{i}]", p)
                        else:
                            st.write(f"{key}[{i}]: file not found ({v})")
                # nested dict (e.g. variant->path)
                elif isinstance(pathinfo, dict):
                    st.write(f"- {key}:")
                    # show non-path nested metadata
                    meta_preview = {k: v for k, v in pathinfo.items() if not isinstance(v, str)}
                    if meta_preview:
                        st.json(meta_preview)
                    for k, v in pathinfo.items():
                        if isinstance(v, str):
                            p = Path(v)
                            if p.exists():
                                _download_if_path(f"Download {key}/{k}", p)
                            else:
                                st.write(f"{key}/{k}: file not found ({v})")
                else:
                    st.write(f"{key}: (unsupported file entry) {pathinfo}")
        return

    # Legacy simple mapping
    st.markdown("**Export keys**")
    for k, v in exports.items():
        if isinstance(v, str) and Path(v).exists():
            _download_if_path(f"Download {k}", Path(v))
        else:
            try:
                st.write(f"{k}: {v}")
            except Exception:
                st.write(f"{k}: (value present)")


# -------------------------
# Page renderer
# -------------------------
def page() -> None:
    render_header()
    st.title("Analysis Results")

    # Safe defaults
    if "craft_data_list" not in st.session_state:
        st.session_state.craft_data_list = []

    if not st.session_state.get("craft_data_list"):
        st.warning("No analyzed crafts found. Please upload and analyze first.")
        return

    st.session_state.export_paths = st.session_state.get("export_paths", {})

    em = st.session_state.get("export_manager")
    if em:
        st.sidebar.success("Export Manager: initialized")
    else:
        st.sidebar.warning("Export Manager not initialized (exports will fail).")
        banner = st.session_state.get("export_init_error")
        if banner:
            st.sidebar.error(banner)

    # Bulk export
    col_bulk_left, col_bulk_right = st.columns([3, 1])
    with col_bulk_left:
        st.markdown("#### Crafts in this session")
    with col_bulk_right:
        if st.button("Export ALL crafts"):
            em_local = st.session_state.get("export_manager")
            if not em_local:
                st.error("ExportManager not initialized. Please ensure it is created in main.py or restart the app.")
            else:
                all_results = {}
                for idx, craft in enumerate(st.session_state.craft_data_list):
                    craft_id = craft.get("craft_id") or craft.get("request_id") or f"craft_{idx+1}"
                    try:
                        out = em_local.export_all(craft, craft_id)
                        st.session_state.export_paths[craft_id] = out
                        all_results[craft_id] = out
                    except Exception as e:
                        logger.exception("Export failed for %s: %s", craft_id, e)
                        st.error(f"Export failed for {craft_id}: {e}")
                if all_results:
                    st.success(f"Exported {len(all_results)} craft(s).")
                    summary = {
                        k: (v.get("metadata") if isinstance(v, dict) and v.get("metadata") else "exported")
                        for k, v in all_results.items()
                    }
                    st.json(summary)

    # Iterate crafts
    for idx, craft in enumerate(st.session_state.craft_data_list):
        craft_id_display = craft.get("craft_id") or craft.get("request_id") or f"craft_{idx+1}"
        st.markdown(f"### Craft #{idx+1} — {craft_id_display}")

        # Fallback status
        status = craft.get("status")
        if status in ("fallback", "failed"):
            with st.container():
                st.error(f"⚠️ Analysis status: {status.upper()} — this result used fallback data or failed to run.")
                notes = craft.get("notes") or []
                if notes:
                    st.write("Notes:", ", ".join(notes))
                error_code = craft.get("error_code") or craft.get("note") or (notes[0] if notes else None)
                if error_code:
                    st.write("Error code:", error_code)
                if craft.get("error_trace"):
                    if st.button(f"View error trace (craft {craft_id_display})", key=f"trace_{idx}"):
                        st.code(craft.get("error_trace")[:10000])
                if st.button(f"Report issue (craft {craft_id_display})", key=f"report_{idx}"):
                    try:
                        path = _write_report(craft, craft_id_display)
                        st.success(f"Report saved to {path}")
                    except Exception as e:
                        logger.exception("Failed to write report for %s: %s", craft_id_display, e)
                        st.error(f"Failed to write report: {e}")

        # Vision / analysis details
        with st.expander("Analysis (vision outputs)", expanded=False):
            try:
                st.json(craft.get("analysis", {}))
            except Exception:
                st.write(craft.get("analysis", {}))

        # Editable fields
        story_key = f"story_{idx}"
        title_key = f"title_{idx}"
        price_key = f"price_{idx}"

        current_story = craft.get("content", {}).get("story", "")
        current_title = craft.get("content", {}).get("title", "")
        current_price = craft.get("market", {}).get("suggested_price", craft.get("market", {}).get("pricing", {}).get("min_price", ""))

        story = st.text_area(f"Story #{idx+1}", value=current_story, key=story_key, height=160)
        title = st.text_input(f"Title #{idx+1}", value=current_title, key=title_key)
        price = st.text_input(f"Suggested price (INR) #{idx+1}", value=str(current_price), key=price_key)

        # Persist edits
        craft.setdefault("content", {})["story"] = story
        craft.setdefault("content", {})["title"] = title
        try:
            if price:
                craft.setdefault("market", {})["suggested_price"] = float(price)
        except Exception:
            craft.setdefault("market", {})["suggested_price"] = price

        # Marketplace previews
        st.subheader("Marketplace Previews")
        craft_key_for_exports = craft.get("craft_id") or craft.get("request_id") or f"craft_{idx+1}"
        stored_export = st.session_state.get("export_paths", {}).get(craft_key_for_exports)
        previews = None
        if stored_export and isinstance(stored_export, dict):
            previews = stored_export.get("payloads")
        if previews:
            st.json(previews)
        else:
            st.info("Previews not generated yet. Use the Export button below.")

        # Hashtags
        st.write("**Hashtags:**", ", ".join(craft.get("content", {}).get("hashtags", [])))

        # Authenticity summary
        authenticity = craft.get("authenticity", {}) or {}
        if authenticity:
            st.markdown("**Authenticity**")
            score = authenticity.get("score")
            if score is None:
                score = authenticity.get("authenticity_confidence")
            explanation = authenticity.get("explanation") or authenticity.get("reason") or ""
            st.write(f"Score: {score if score is not None else 'N/A'}%")
            if explanation:
                st.write(f"Explanation: {explanation}")

        # Audio playback
        audio_played = False
        audio_candidates = [
            craft.get("narration_path"),
            craft.get("narration"),
            craft.get("narration_file"),
            craft.get("audio"),
            craft.get("audio_path"),
        ]
        audio_path = next((a for a in audio_candidates if a), None)
        if audio_path:
            try:
                p = Path(audio_path)
                if p.exists():
                    st.audio(str(p))
                    audio_played = True
                else:
                    st.warning(f"Narration file referenced but not found: {p.name}")
            except Exception:
                logger.exception("Failed to play narration for %s", craft_id_display)
                st.info("Narration present but cannot load audio preview.")

        if not audio_played:
            lang = craft.get("content", {}).get("lang", "en")
            if not _attempt_play_fallback_audio(lang):
                st.info("No narration available. (Enable TTS or add fallback audio to data/fallback_audio/)")

        # Action buttons
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            if st.button(f"Generate Exports (craft #{idx+1})", key=f"export_{idx}"):
                em_local = st.session_state.get("export_manager")
                if not em_local:
                    st.error("ExportManager not initialized. Please configure it in main.py.")
                else:
                    craft_id = craft.get("craft_id") or craft.get("request_id") or f"craft_{idx+1}"
                    try:
                        paths = em_local.export_all(craft, craft_id)
                        st.session_state.export_paths[craft_id] = paths
                        st.success("Exports generated.")
                    except Exception as e:
                        logger.exception("Export error for %s: %s", craft_id, e)
                        st.error(f"Export error: {e}")
        with col2:
            if st.button(f"Save Draft (craft #{idx+1})", key=f"save_{idx}"):
                username = st.session_state.get("username", "guest")
                path = Path("session_data")
                path.mkdir(parents=True, exist_ok=True)
                try:
                    with open(path / f"{username}.json", "w", encoding="utf-8") as f:
                        json.dump(st.session_state.get("craft_data_list", []), f, ensure_ascii=False, indent=2)
                    st.success("Draft saved.")
                except Exception as e:
                    logger.exception("Failed to save draft for %s: %s", username, e)
                    st.error(f"Failed to save draft: {e}")
        with col3:
            if st.button("Request Regenerate", key=f"regen_{idx}"):
                st.info("Regenerate request sent (placeholder).")

            # Generate Reel button: call Backend API instead of local processing
            if st.button(f"Generate Reel (craft #{idx+1})", key=f"make_reel_{idx}"):
                try:
                    st.info("Generating reel via Backend API... this may take several seconds.")
                    title = craft.get("content", {}).get("title") or ""
                    story_txt = craft.get("content", {}).get("story", "") or ""
                    sents = [s.strip() for s in story_txt.split(". ") if s.strip()]
                    overlay = [title] + sents[:2]
                    narration = craft.get("narration_path") or craft.get("narration") or craft.get("narration_file")
                    image_for_reel = craft.get("image_path") or craft.get("image") or craft.get("analysis", {}).get("image_path")
                    
                    # Call Backend API
                    api_base = os.getenv("COMMUNITY_API_URL", "http://localhost:8000")
                    demo_key = os.getenv("DEMO_API_KEY", "craft_demo_key_2025")
                    headers = {"X-API-Key": demo_key, "X-Demo-User-ID": st.session_state.get("username", "guest")}
                    payload = {
                        "image_path": image_for_reel,
                        "audio_path": narration,
                        "text_lines": overlay,
                        "duration": 20
                    }
                    resp = requests.post(f"{api_base}/tools/generate_reel", json=payload, headers=headers, timeout=60)
                    
                    if resp.status_code == 200:
                        result = resp.json()
                        reel_path = result.get("reel_path")
                        if reel_path:
                            st.success("Reel generated successfully.")
                            try:
                                st.video(str(reel_path))
                            except Exception:
                                st.write(f"Reel created: {reel_path}")
                            st.session_state.export_paths.setdefault(craft.get("craft_id") or craft_key_for_exports, {})["reel"] = reel_path
                        else:
                            st.warning("Reel generation completed but no path returned.")
                    else:
                        st.error(f"Backend API error: {resp.status_code} - {resp.text}")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to Backend API. Ensure the FastAPI service is running.")
                    logger.exception("Backend connection failed for reel generation")
                except Exception as e:
                    logger.exception("Reel generation failed for %s: %s", craft_id_display, e)
                    st.error(f"Reel generation failed: {e}")


    # End crafts loop

    # Render generated export files summary if any
    if st.session_state.get("export_paths"):
        st.markdown("### Generated Export Files")
        for craft_key, exports in st.session_state.export_paths.items():
            st.write(f"Craft: {craft_key}")
            try:
                _render_export_results(exports, craft_key)
            except Exception:
                logger.exception("Error rendering export results for %s", craft_key)
                st.write("Error rendering export results for", craft_key)
