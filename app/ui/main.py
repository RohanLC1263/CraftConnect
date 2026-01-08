# app/ui/main.py
"""
CraftConnect — Streamlit entrypoint (production-grade)

Responsibilities:
- Initialize runtime directories and session state robustly
- Safe, tolerant imports of core components (CraftAnalyzer, ExportManager)
- Provide UI layout: header, sidebar, pages
- Expose safe wrappers to run async pipelines inside Streamlit
- Lightweight health checks for critical components
- Clear error handling and diagnostics for demo/hardened mode
"""

from __future__ import annotations

import os
import sys
import re
import json
import logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Optional, Dict, Any

import streamlit as st

# ----- Setup project root so local imports work from different CWDs -----
PROJECT_ROOT = Path(__file__).resolve().parents[2]  # repo root when file is app/ui/main.py
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# ----- Logging -----
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "app_ui.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("craftconnect.ui")

# ----- Thread pool for blocking operations -----
EXECUTOR = ThreadPoolExecutor(max_workers=int(os.getenv("WORKER_THREADS", "6")))

# ----- Defensive imports (UI pages, core components, helpers) -----
upload_page = results_page = community_page = mentor_page = co_creation_page = None
CraftAnalyzer = None
ExportManager = None
run_coroutine_in_new_loop = None

try:
    # Preferred imports (packaged app)
    from app.core.craft_analyzer import CraftAnalyzer  # type: ignore
    from app.api.export_manager import ExportManager  # type: ignore
    from app.ui.pages import upload_page, results_page, community_page, mentor_page, co_creation_page  # type: ignore
    from app.helpers.async_runner import run_coroutine_in_new_loop  # type: ignore
except Exception:
    # Developer fallback: try importing relative modules when running from repo root
    try:
        pkg_root = PROJECT_ROOT / "app"
        sys.path.insert(0, str(pkg_root))
        from core.craft_analyzer import CraftAnalyzer  # type: ignore
        from api.export_manager import ExportManager  # type: ignore
        from ui.pages import upload_page, results_page, community_page, mentor_page, co_creation_page  # type: ignore
        from helpers.async_runner import run_coroutine_in_new_loop  # type: ignore
    except Exception as e:
        # Non-fatal: continue with graceful degradations — pages may still work in demo mode
        logger.exception("Non-fatal import failure (continuing in degraded/demo mode): %s", e)

# ----- Streamlit page config (call once) -----
try:
    st.set_page_config(
        page_title="CraftConnect - AI Heritage Innovation Lab",
        page_icon="🏺",
        layout="wide",
        initial_sidebar_state="expanded",
    )
except Exception:
    # set_page_config can only be called once; ignore if already set
    pass

# ----- Small UI CSS polish -----
st.markdown(
    """
    <style>
      .main-header { background: linear-gradient(90deg, #8B4513, #DAA520); padding: 1rem; border-radius: 10px; color: white; margin-bottom:1rem;}
      .demo-badge { background: #ff6b35; color: white; padding:0.25rem 0.6rem; border-radius:12px; font-weight:700; }
      .success-metric { background:#10b981; color:white; padding:0.5rem; border-radius:8px; text-align:center; }
      .warning-banner { background:#fff3cd; border:1px solid #ffeeba; padding:0.6rem; border-radius:6px; color:#856404; margin-bottom:0.75rem; }
      .danger-banner { background:#f8d7da; border:1px solid #f5c6cb; padding:0.6rem; border-radius:6px; color:#721c24; margin-bottom:0.75rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----- Ensure runtime directories exist -----
RUNTIME_DIRS = [
    PROJECT_ROOT / "temp_uploads",
    PROJECT_ROOT / "data" / "exports",
    PROJECT_ROOT / "data" / "audio_cache",
    PROJECT_ROOT / "data" / "audio_outputs",
    PROJECT_ROOT / "data" / "fallback_audio",
    PROJECT_ROOT / "logs",
    PROJECT_ROOT / "logs" / "fallback_reports",
    PROJECT_ROOT / "session_data",
]
for d in RUNTIME_DIRS:
    try:
        Path(d).mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.warning("Could not create runtime dir %s: %s", d, e)

# ----- Utilities -----
def sanitize_filename(name: str, max_len: int = 50) -> str:
    """Produce a safe filename fragment."""
    if not name:
        return "unknown"
    safe = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(name))
    return safe[:max_len]

def save_session_to_file(username: str, data: Dict[str, Any]) -> Path:
    """Persist session data for the user to disk."""
    try:
        p = PROJECT_ROOT / "session_data"
        p.mkdir(parents=True, exist_ok=True)
        filename = p / f"{sanitize_filename(username)}.json"
        with open(filename, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        logger.info("Saved session for %s -> %s", username, filename)
        return filename
    except Exception:
        logger.exception("Failed saving session for %s", username)
        raise

def load_session_from_file(username: str) -> Optional[Dict[str, Any]]:
    try:
        filename = PROJECT_ROOT / "session_data" / f"{sanitize_filename(username)}.json"
        if filename.exists():
            with open(filename, "r", encoding="utf-8") as fh:
                return json.load(fh)
    except Exception:
        logger.exception("Failed loading session for %s", username)
    return None

# ----- Async wrapper fallback -----
if not run_coroutine_in_new_loop:
    def run_coroutine_in_new_loop(coro):
        """
        Conservative fallback: execute coroutine in a background thread using asyncio.run.
        Intended for environments where helper import failed.
        """
        import threading
        res_holder = {}

        def _runner():
            import asyncio as _asyncio
            try:
                res_holder["result"] = _asyncio.run(coro)
            except Exception as ex:
                res_holder["error"] = ex

        t = threading.Thread(target=_runner, daemon=True)
        t.start()
        t.join()
        if "error" in res_holder:
            raise res_holder["error"]
        return res_holder.get("result")

# ----- Session initialization -----
def initialize_session_state() -> None:
    """Create and populate Streamlit session_state keys used across the app."""
    if st.session_state.get("initialized"):
        return

    st.session_state.initialized = True
    st.session_state.page = "Upload & Analyze"
    st.session_state.craft_data_list = []
    st.session_state.export_paths = {}
    st.session_state.edited_content = {}
    st.session_state.user_authenticated = False
    st.session_state.username = None
    st.session_state.analysis_summary = {}
    st.session_state.fallback_count = 0
    st.session_state.export_init_error = None

    # Initialize CraftAnalyzer defensively
    try:
        if CraftAnalyzer:
            st.session_state.craft_analyzer = CraftAnalyzer()
            logger.info("CraftAnalyzer initialized")
        else:
            st.session_state.craft_analyzer = None
            logger.warning("CraftAnalyzer not available (running in demo fallback mode).")
    except Exception as e:
        logger.exception("CraftAnalyzer init failed: %s", e)
        st.session_state.craft_analyzer = None

    # Initialize ExportManager defensively
    try:
        if ExportManager:
            em = ExportManager()
            # check readiness via is_ready hook if present
            ready = True
            if hasattr(em, "is_ready"):
                try:
                    ready = bool(em.is_ready())
                except Exception:
                    ready = False
            if not ready:
                raise RuntimeError("ExportManager reported not-ready")
            st.session_state.export_manager = em
            logger.info("ExportManager initialized and ready")
        else:
            st.session_state.export_manager = None
            logger.warning("ExportManager not available (exports disabled).")
    except Exception as e:
        logger.exception("ExportManager init failed: %s", e)
        st.session_state.export_manager = None
        st.session_state.export_init_error = f"ExportManager init failed: {e}"

    # Compatibility shim used by older UI code
    st.session_state.analyze_images_async = analyze_images_via_safe_runner  # defined below

# ----- Helpers used by pages -----
async def _analyze_single_path_async(craft_analyzer, path: str, craft_id: Optional[str] = None) -> Dict[str, Any]:
    """Call craft_analyzer.run_pipeline asynchronously and normalize keys."""
    if not hasattr(craft_analyzer, "run_pipeline"):
        raise RuntimeError("craft_analyzer missing required method 'run_pipeline'")

    logger.info("Invoking craft_analyzer.run_pipeline path=%s craft_id=%s", path, craft_id)
    result = await craft_analyzer.run_pipeline(path, craft_id=craft_id)
    if isinstance(result, dict):
        result.setdefault("request_id", result.get("request_id") or (craft_id or Path(path).name))
        result.setdefault("craft_id", result.get("craft_id") or craft_id or result.get("request_id"))
        result.setdefault("image_path", result.get("image_path") or path)
        result.setdefault("image_filename", result.get("image_filename") or (Path(result.get("image_path") or path).name))
    return result

async def analyze_images_async_internal(temp_paths):
    """
    Accepts list[str] or list[dict {'path','craft_id','name'}]
    Returns list[dict] results
    """
    craft_analyzer = st.session_state.get("craft_analyzer")
    if not craft_analyzer:
        raise RuntimeError("CraftAnalyzer not initialized")

    results = []
    for entry in temp_paths:
        try:
            if isinstance(entry, dict):
                p = entry.get("path")
                cid = entry.get("craft_id")
            else:
                p = entry
                cid = None

            if not p:
                raise ValueError("Invalid path entry: %r" % (entry,))

            res = await _analyze_single_path_async(craft_analyzer, p, craft_id=cid)
            if isinstance(res, dict) and res.get("status") == "fallback":
                st.session_state.fallback_count = st.session_state.get("fallback_count", 0) + 1
            results.append(res)
        except Exception as e:
            logger.exception("Image analysis failed for %s: %s", entry, e)
            fallback = {"status": "failed", "image_path": (entry.get("path") if isinstance(entry, dict) else entry), "error": str(e)}
            if isinstance(entry, dict) and entry.get("craft_id"):
                fallback["craft_id"] = entry.get("craft_id")
            st.session_state.fallback_count = st.session_state.get("fallback_count", 0) + 1
            results.append(fallback)
    return results

def analyze_images_via_safe_runner(temp_paths):
    """Sync wrapper for Streamlit that uses run_coroutine_in_new_loop to execute async analysis safely."""
    return run_coroutine_in_new_loop(analyze_images_async_internal(temp_paths))

# ----- Simple demo auth UI -----
def login_ui() -> None:
    st.header("🔐 Login to CraftConnect")
    username = st.text_input("Username", max_chars=30, key="login_username")
    password = st.text_input("Password", type="password", max_chars=64, key="login_password")
    st.checkbox("Remember me", key="login_remember")
    if st.button("Login", key="login_submit"):
        if username and password and len(password) >= 6:
            st.session_state.user_authenticated = True
            st.session_state.username = username
            st.success(f"Welcome, {username}!")
            # Optionally restore previous session
            session_data = load_session_from_file(username)
            if session_data:
                st.session_state.craft_data_list = session_data.get("craft_data_list", [])
                st.session_state.export_paths = session_data.get("export_paths", {})
                st.session_state.edited_content = session_data.get("edited_content", {})
        else:
            st.error("Invalid credentials or password too short (min 6 chars).")

def require_login() -> None:
    """Stops the page if user is not authenticated (simple demo auth)."""
    if not st.session_state.get("user_authenticated", False):
        login_ui()
        st.stop()

# ----- UI building blocks -----
def render_header() -> None:
    st.markdown(
        """
        <div class="main-header" role="banner" aria-label="Application header">
          <h1 style="margin:0">🏺 CraftConnect</h1>
          <div style="display:flex;gap:12px;margin-top:6px;">
            <span class="demo-badge">HACKATHON DEMO</span>
            <div style="color:#fff;opacity:0.95">AI-Powered Heritage Innovation Lab</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def render_sidebar() -> None:
    st.sidebar.title("📂 Navigation")

    # components health
    craft_analyzer = st.session_state.get("craft_analyzer")
    if craft_analyzer and hasattr(craft_analyzer, "health_check"):
        try:
            health = craft_analyzer.health_check()
            ready_count = sum(1 for v in health.values() if v)
            total = len(health) or 1
            st.sidebar.success(f"✓ Components Ready: {ready_count}/{total}")
            with st.sidebar.expander("System Status", expanded=False):
                for comp, ok in health.items():
                    icon = "✅" if ok else "❌"
                    st.write(f"{icon} {comp.replace('_',' ').title()}")
        except Exception:
            st.sidebar.warning("⚠️ System status unavailable")
    else:
        st.sidebar.warning("Analyzer unavailable (demo mode or init failed)")

    # export manager status
    export_err = st.session_state.get("export_init_error")
    if export_err:
        st.sidebar.markdown(f'<div class="danger-banner">Export initialization error: {export_err}</div>', unsafe_allow_html=True)

    # fallback banner
    fc = st.session_state.get("fallback_count", 0)
    if fc > 0:
        st.sidebar.markdown(f'<div class="warning-banner">⚠️ {fc} fallback(s) occurred during this session.</div>', unsafe_allow_html=True)

    pages = ["Upload & Analyze", "Co-Creation Studio", "Results", "Community", "Mentor"]
    current = st.session_state.get("page", pages[0])
    try:
        idx = pages.index(current)
    except ValueError:
        idx = 0
    selection = st.sidebar.radio("Go to", pages, index=idx)
    st.session_state.page = selection

    # summary metrics
    summary = st.session_state.get("analysis_summary") or {}
    if summary:
        st.sidebar.markdown("### Session Summary")
        st.sidebar.metric("Images Analyzed", summary.get("total", 0))
        st.sidebar.metric("Success Rate", f"{summary.get('successful', 0)}/{summary.get('total', 0)}")
        avg_time = summary.get("avg_processing_time")
        if avg_time:
            st.sidebar.metric("Avg Processing (s)", f"{avg_time:.1f}")

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Demo Features")
    st.sidebar.write("✅ AI Craft Analysis")
    st.sidebar.write("✅ Content Generation")
    st.sidebar.write("✅ Voice Narration")
    st.sidebar.write("✅ Market Intelligence")
    st.sidebar.write("✅ Multi-Platform Export")

def render_demo_metrics() -> None:
    data_list = st.session_state.get("craft_data_list", [])
    if not data_list:
        return

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f'<div class="success-metric">Total Crafts<br><strong>{len(data_list)}</strong></div>', unsafe_allow_html=True)

    with col2:
        successful = len([d for d in data_list if d.get("status") == "completed"])
        st.markdown(f'<div class="success-metric">Successful<br><strong>{successful}</strong></div>', unsafe_allow_html=True)

    with col3:
        avg_time = (sum(d.get("processing_time", 0) for d in data_list) / len(data_list)) if data_list else 0
        st.markdown(f'<div class="success-metric">Avg Time<br><strong>{avg_time:.1f}s</strong></div>', unsafe_allow_html=True)

    with col4:
        with_audio = len([d for d in data_list if d.get("narration_path") or d.get("narration")])
        st.markdown(f'<div class="success-metric">With Audio<br><strong>{with_audio}</strong></div>', unsafe_allow_html=True)

# ----- Main app flow -----
def main() -> None:
    initialize_session_state()
    render_header()
    render_sidebar()

    # Gate upload/results for demo auth (adjust per your needs)
    if st.session_state.page in ("Upload & Analyze", "Results"):
        require_login()

    if st.session_state.get("craft_data_list"):
        render_demo_metrics()
        st.markdown("---")

    # Route pages safely
    try:
        page = st.session_state.page
        if page == "Upload & Analyze":
            if upload_page and hasattr(upload_page, "page"):
                upload_page.page()
            else:
                st.error("Upload page unavailable.")
        elif page == "Co-Creation Studio":
            if co_creation_page and hasattr(co_creation_page, "page"):
                co_creation_page.page()
            else:
                st.error("Co-Creation Studio page unavailable.")
        elif page == "Results":
            if results_page and hasattr(results_page, "page"):
                results_page.page()
            else:
                st.error("Results page unavailable.")
        elif page == "Community":
            if community_page and hasattr(community_page, "page"):
                community_page.page()
            else:
                st.error("Community page unavailable.")
        elif page == "Mentor":
            if mentor_page and hasattr(mentor_page, "page"):
                mentor_page.page()
            else:
                st.error("Mentor page unavailable.")
        else:
            st.error(f"Unknown page: {page}")
    except Exception as e:
        logger.exception("Page rendering error: %s", e)
        st.error("An unexpected error occurred while rendering the page.")
        st.markdown("### Demo Fallback")
        st.info("The application encountered an error. You may restart the app or open logs for details.")
        if st.button("Reset Application State"):
            st.session_state.clear()
            st.experimental_rerun()

    st.markdown("---")
    st.markdown(
        """
        <div style="text-align:center;color:#666;font-size:0.9rem;">
          <p>CraftConnect AI Heritage Innovation Lab | Demo</p>
          <p>Empowering artisans through AI-powered digital transformation</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

if __name__ == "__main__":
    main()
