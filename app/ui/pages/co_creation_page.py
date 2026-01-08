# app/ui/pages/co_creation_page.py
"""
Co-Creation Studio — final polished page.

Shows Trends, Design Fusion ideas, Color Palettes, Seasonal adaptations,
and Export Market Analysis for a selected craft. Defensive & demo-friendly.
"""

from pathlib import Path
import json
import time
import logging
from typing import Any, Dict, List, Optional

import streamlit as st

from app.ui.components.header import render_header

logger = logging.getLogger("co_creation_page")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

# --- Defensive imports ---
try:
    from app.api.co_creation_service import build_studio_package
except Exception:
    build_studio_package = None
    logger.warning("co_creation_service not available; the page will use local fallbacks.")

try:
    from app.ui.components.trend_card import show_trend_card
except Exception:
    show_trend_card = None

try:
    from app.ui.components.fusion_card import show_fusion_card
except Exception:
    show_fusion_card = None

try:
    from app.ui.components.color_swatches import show_color_swatches
except Exception:
    show_color_swatches = None

# Lower-level helpers (fallbacks)
try:
    from app.helpers.trend_helper import get_trends, load_trends, load_market_prefs, get_market_pref
except Exception:
    get_trends = None
    load_trends = None
    load_market_prefs = None
    get_market_pref = None

try:
    from app.helpers.seasonal_helper import generate_seasonal_variants, get_seasonal_templates
except Exception:
    generate_seasonal_variants = None
    get_seasonal_templates = None

EXPORT_DIR = Path("data/exports/co_creation")
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

DEMO_BACKUP = Path("deployment/demo_backup/demo_banarasi_1.json")


def _save_export(craft_id: str, payload: Dict[str, Any]) -> Optional[str]:
    ts = time.strftime("%Y%m%dT%H%M%SZ")
    safe = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in craft_id)[:80]
    fname = EXPORT_DIR / f"{safe}_co_creation_{ts}.json"
    try:
        with open(fname, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        return str(fname)
    except Exception:
        logger.exception("Failed to save export")
        return None


def _download_json_button(obj: Any, filename: str, label: str = "Download JSON"):
    st.download_button(label, data=json.dumps(obj, ensure_ascii=False, indent=2),
                       file_name=filename, mime="application/json")


def _show_palette_block_from_palette(palette):
    if not palette:
        st.info("No palette available.")
        return
    if show_color_swatches:
        try:
            show_color_swatches(palette, allow_copy=True)
            return
        except Exception:
            logger.exception("show_color_swatches failed; falling back")
    cols = st.columns(min(len(palette), 6))
    for c, p in zip(cols, palette):
        hexv = p.get("hex") if isinstance(p, dict) else p
        with c:
            st.markdown(f"<div style='width:100%;height:60px;background:{hexv};border-radius:6px;'></div>", unsafe_allow_html=True)
            st.write(hexv)


def page():
    try:
        st.set_page_config(page_title="Co-Creation Studio", layout="wide")
    except Exception:
        pass

    render_header()
    st.title("🎨 AI Co-Creation Studio")
    st.write("Transform an analyzed craft into trend-aware design ideas, palettes, seasonal variants, and market guidance.")

    crafts: List[Dict] = st.session_state.get("craft_data_list", [])
    if not crafts:
        st.info("No analyzed crafts in session.")
        col_a, col_b = st.columns([1, 1])
        with col_a:
            if DEMO_BACKUP.exists() and st.button("Load demo craft (recommended)", key="load_demo_craft"):
                try:
                    demo = json.load(open(DEMO_BACKUP, "r", encoding="utf-8"))
                    st.session_state["craft_data_list"] = [demo]
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to load demo backup: {e}")
        with col_b:
            st.write("Or run `Upload & Analyze` first to add crafts to session.")
        return

    # Select craft
    opts = []
    for i, c in enumerate(crafts):
        cid = c.get("craft_id") or c.get("request_id") or f"craft_{i+1}"
        title = (c.get("content", {}).get("title") or c.get("content", {}).get("story") or "")[:80] or cid
        opts.append((cid, title))
    labels = [f"{i+1}. {t[1]}" for i, t in enumerate(opts)]
    sel = st.selectbox("Select craft to co-create with", options=list(range(len(labels))),
                       format_func=lambda i: labels[i], key="co_creation_select")
    craft_idx = sel
    craft = crafts[craft_idx]
    craft_id = craft.get("craft_id") or craft.get("request_id") or f"craft_{craft_idx+1}"
    st.markdown(f"**Selected:** `{craft_id}`")

    package_key = f"co_creation_pkg_{craft_id}"
    package = st.session_state.get(package_key)
    img_path = craft.get("image_path") or craft.get("image") or craft.get("analysis", {}).get("image_path")

    if package is None:
        try:
            if build_studio_package:
                package = build_studio_package(img_path or "", craft, target_countries=["United States", "Germany"])
            else:
                package = None
        except Exception:
            logger.exception("build_studio_package failed")
            package = None
        st.session_state[package_key] = package

    # Layout
    left_col, mid_col, right_col = st.columns([1, 1, 1])

    # Left: Image & palette
    with left_col:
        st.subheader("Image & Palette")
        if img_path and Path(img_path).exists():
            st.image(str(img_path), use_column_width=True)
            palette_info = None
            if package and isinstance(package, dict):
                palette_info = package.get("palette")
            if not palette_info:
                palette_info = craft.get("palette") or craft.get("analysis", {}).get("palette")
            if palette_info:
                _show_palette_block_from_palette(palette_info)
            else:
                st.info("Palette not precomputed. Use 'Suggest Fusion Ideas' to compute on-the-fly (if supported).")
        else:
            st.warning("No image found for this craft. If you want to demo, load the demo craft.")

    # Middle: Trends & Fusion
    with mid_col:
        st.subheader("Global Trends")
        trends = []
        try:
            if package and isinstance(package, dict):
                trends = package.get("trends") or []
            elif get_trends:
                trends = get_trends(limit=3) or []
        except Exception:
            logger.exception("Failed to load trends")
            trends = []

        if trends:
            for t in trends:
                if show_trend_card:
                    try:
                        show_trend_card(t, compact=True)
                    except Exception:
                        st.markdown(f"**{t.get('title','Untitled')}**")
                        st.write(t.get("summary", "")[:220])
                        st.caption(f"Examples: {', '.join(t.get('sample_applications', [])[:3])}")
                else:
                    st.markdown(f"**{t.get('title','Untitled')}**")
                    st.write(t.get("summary", "")[:220])
                    st.caption(f"Examples: {', '.join(t.get('sample_applications', [])[:3])}")
        else:
            st.info("No trend data available (using local defaults).")

        st.markdown("---")
        st.subheader("Design Fusion")
        existing_fusions = craft.get("fusion_suggestions") or (package.get("fusion_suggestions") if package else None) or []
        if existing_fusions:
            st.write("Existing suggestions:")
            for i, s in enumerate(existing_fusions[:5]):
                try:
                    item = {"idea": s} if isinstance(s, str) else s
                    if show_fusion_card:
                        show_fusion_card(item, idx=i)
                    else:
                        st.write(f"{i+1}. {item.get('idea')}")
                except Exception:
                    st.write(f"{i+1}. {s}")

        if st.button("Suggest Fusion Ideas", key=f"suggest_fusion_{craft_idx}"):
            with st.spinner("Generating fusion suggestions..."):
                try:
                    if package and package.get("fusion_suggestions"):
                        suggestions = [f.get("idea") if isinstance(f, dict) else f for f in package.get("fusion_suggestions", [])]
                    else:
                        craft_name = craft.get("content", {}).get("title") or craft.get("analysis", {}).get("craft_name", "This craft")
                        suggestions = [
                            f"Modern home accessory inspired by {craft_name}, using a toned-down color palette and minimalist form.",
                            f"Adapt motifs into small wearable accessories (scarves, belts) with premium finishes.",
                            f"Limited-edition collaboration: reimagine motifs on a premium small-batch product for urban buyers."
                        ]
                except Exception:
                    logger.exception("Fusion suggestion generation failed")
                    suggestions = [
                        "Fallback: modern home accessory using traditional motifs.",
                        "Fallback: wearable reinterpretation aimed at younger urban buyers.",
                        "Fallback: limited edition gift set emphasizing provenance."
                    ]
                craft.setdefault("fusion_suggestions", suggestions)
                st.success("Fusion suggestions ready.")
                for i, s in enumerate(suggestions):
                    try:
                        show_fusion_card({"idea": s, "rationale": "Auto-generated idea", "sample_product": ""}, idx=i)
                    except Exception:
                        st.write(f"{i+1}. {s}")

                if st.button("Save Fusion Ideas", key=f"save_fusion_{craft_idx}"):
                    payload = {"craft_id": craft_id, "fusion_suggestions": suggestions, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")}
                    saved = _save_export(craft_id, payload)
                    if saved:
                        st.success(f"Saved fusion ideas to {saved}")
                        _download_json_button(payload, f"{craft_id}_fusion.json", label="Download Fusion JSON")

    # Right: Market notes & Seasonal
    with right_col:
        st.subheader("Export Market Analysis")
        pref_map = {}
        try:
            if load_market_prefs:
                pref_map = load_market_prefs() or {}
        except Exception:
            pref_map = {}

        markets = list(pref_map.keys()) if pref_map else ["United States", "Germany", "UAE"]
        country = st.selectbox("Target country", options=markets, key=f"market_country_{craft_idx}")
        market_info = pref_map.get(country, {}) if pref_map else {}

        if market_info:
            st.markdown(f"**{country}**")
            st.write(market_info.get("preferences_summary", ""))
            if market_info.get("colors"):
                st.write("Suggested colors:", ", ".join(market_info.get("colors", [])))
            if market_info.get("sensitivities"):
                st.write("Cultural notes:", ", ".join(market_info.get("sensitivities", [])))
            if market_info.get("pricing_note"):
                st.write("Pricing note:", market_info.get("pricing_note"))
            if st.button("Export Market Pack", key=f"export_market_{craft_idx}"):
                payload = {"craft_id": craft_id, "country": country, "market_info": market_info, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ")}
                saved = _save_export(craft_id, payload)
                if saved:
                    st.success(f"Market pack saved to {saved}")
                    _download_json_button(payload, f"{craft_id}_marketpack_{country}.json", label="Download Market Pack")
        else:
            st.info("No market preference data available for this selection.")

        st.markdown("---")
        st.subheader("Seasonal Adaptations")
        seasons = get_seasonal_templates() if get_seasonal_templates else ["Diwali", "Christmas", "Eid"]
        festival = st.selectbox("Festival / Season", options=seasons, key=f"season_{craft_idx}")
        if st.button("Generate Seasonal Ideas", key=f"season_gen_{craft_idx}"):
            with st.spinner("Generating seasonal variants..."):
                try:
                    if package and package.get("seasonal_variants"):
                        variants = package.get("seasonal_variants")
                    elif generate_seasonal_variants:
                        variants = generate_seasonal_variants(craft.get("content", {}).get("title") or craft.get("analysis", {}).get("craft_name", ""), festival)
                    else:
                        variants = [
                            f"{festival} special: Limited edition set emphasizing traditional motifs.",
                            f"{festival} gift pack: curated items with festival packaging."
                        ]
                except Exception:
                    logger.exception("Seasonal generation failed")
                    variants = ["Fallback seasonal idea 1", "Fallback seasonal idea 2"]
                st.success("Seasonal ideas generated.")
                for v in variants:
                    st.write("- " + v)
                if st.button("Save Seasonal Ideas", key=f"save_season_{craft_idx}"):
                    payload = {"craft_id": craft_id, "festival": festival, "variants": variants, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")}
                    saved = _save_export(craft_id, payload)
                    if saved:
                        st.success(f"Saved seasonal ideas to {saved}")
                        _download_json_button(payload, f"{craft_id}_seasonal_{festival}.json", label="Download Seasonal JSON")

    # Bottom quick actions
    st.markdown("---")
    st.write("### Quick actions")
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("Open in Results page", key=f"open_results_{craft_idx}"):
            st.session_state.page = "Results"
            st.rerun()
    with col2:
        if st.button("Download Full Co-Creation Package", key=f"download_pkg_{craft_idx}"):
            final_pkg = st.session_state.get(package_key)
            if not final_pkg:
                try:
                    if build_studio_package:
                        final_pkg = build_studio_package(img_path or "", craft, target_countries=[country])
                    else:
                        final_pkg = {
                            "trends": trends,
                            "fusion_suggestions": craft.get("fusion_suggestions", []),
                            "palette": craft.get("palette", []),
                            "seasonal_variants": craft.get("seasonal_suggestions", []),
                            "market_notes": {country: market_info}
                        }
                except Exception:
                    logger.exception("Failed to build final package for download")
                    final_pkg = {
                        "trends": trends,
                        "fusion_suggestions": craft.get("fusion_suggestions", []),
                        "palette": craft.get("palette", []),
                        "seasonal_variants": craft.get("seasonal_suggestions", []),
                        "market_notes": {country: market_info}
                    }
            _download_json_button(final_pkg, f"{craft_id}_co_creation_package.json", label="Download Co-Creation Package")
    with col3:
        if st.button("Refresh", key=f"refresh_{craft_idx}"):
            if package_key in st.session_state:
                del st.session_state[package_key]
            st.rerun()

    st.write("End of Co-Creation Studio page.")
