# app/ui/pages/upload_page.py
import streamlit as st
from PIL import Image
import io
import time
import hashlib
import logging
from pathlib import Path
from typing import List, Dict

from app.ui.components.header import render_header
from app.helpers.async_runner import run_coroutine_in_new_loop

logger = logging.getLogger("upload_page")
logger.setLevel(logging.INFO)

TEMP_UPLOAD_DIR = Path("temp_uploads")
TEMP_UPLOAD_DIR.mkdir(exist_ok=True, parents=True)

# optional HEIF/HEIC support
try:
    import pillow_heif  # noqa
    HEIF_AVAILABLE = True
except Exception:
    HEIF_AVAILABLE = False

ALLOWED_EXT = (".jpg", ".jpeg", ".png", ".heic", ".heif")
MAX_SIZE_BYTES = 10 * 1024 * 1024
MIN_WIDTH, MIN_HEIGHT = 640, 480


def _validate_image_bytes(name: str, raw: bytes):
    # size check
    if len(raw) > MAX_SIZE_BYTES:
        return False, f"{name}: file too large (>10MB)."

    # try to open and verify minimum resolution
    try:
        if name.lower().endswith((".heic", ".heif")):
            if not HEIF_AVAILABLE:
                return False, f"{name}: HEIC image uploaded. Install pillow-heif or convert to JPG/PNG."
            heif = pillow_heif.read_heif(raw)
            img = Image.frombytes(mode=heif.mode, size=heif.size, data=heif.data)
        else:
            img = Image.open(io.BytesIO(raw))
        img = img.convert("RGB")
        w, h = img.size
        if w < MIN_WIDTH or h < MIN_HEIGHT:
            return False, f"{name}: resolution too small ({w}x{h}). Minimum {MIN_WIDTH}x{MIN_HEIGHT}."
    except Exception as e:
        return False, f"{name}: invalid image or corrupted ({e})."
    return True, None


def _save_temp_file_bytes(raw: bytes, original_name: str) -> str:
    """
    Save raw bytes to temp_uploads and return path.
    Uses a content-hash filename so reuploads dedupe.
    """
    h = hashlib.sha256(raw).hexdigest()[:12]
    ext = Path(original_name).suffix.lower() or ".jpg"
    filename = f"{Path(original_name).stem}_{h}{ext}"
    dest = TEMP_UPLOAD_DIR / filename
    if not dest.exists():
        with open(dest, "wb") as f:
            f.write(raw)
    return str(dest)


def _stable_craft_id_from_bytes(raw: bytes, original_name: str) -> str:
    # use short hash for craft_id
    h = hashlib.sha256(raw).hexdigest()[:12]
    stem = Path(original_name).stem
    return f"{stem}_{h}"


def _normalize_result(res: dict, craft_id: str, path: str):
    """
    Ensure the result dict contains canonical fields expected by the rest of the app.
    """
    if not isinstance(res, dict):
        return {
            "status": "failed",
            "craft_id": craft_id,
            "request_id": None,
            "image_path": path,
            "image_filename": Path(path).name,
            "error": str(res)
        }

    # canonicalization
    res.setdefault("request_id", res.get("request_id") or craft_id or f"req_{int(time.time())}")
    res.setdefault("craft_id", res.get("craft_id") or craft_id or res.get("request_id"))
    res.setdefault("image_path", res.get("image_path") or path)
    res.setdefault("image_filename", Path(res["image_path"]).name if res.get("image_path") else Path(path).name)

    # ensure content/market/market.pricing keys are present (defensive)
    res.setdefault("content", res.get("content") or {})
    res.setdefault("market", res.get("market") or {})
    # keep backward-compatible authenticity structure
    if "authenticity" in res and isinstance(res["authenticity"], dict):
        res["authenticity"].setdefault("score", res["authenticity"].get("score", res["authenticity"].get("authenticity_confidence", 0)))
        res["authenticity"].setdefault("authenticity_confidence", res["authenticity"].get("authenticity_confidence", res["authenticity"].get("score", 0)))
    else:
        res.setdefault("authenticity", {"score": 0.0, "authenticity_confidence": 0.0})

    return res


def page():
    render_header()
    st.title("Upload & Analyze")
    st.write("Upload clear photos of your craft. Aim for natural lighting and focus on the details.")
    st.info("Supported types: JPG, PNG, HEIC — Max 10 MB each.")

    uploaded_files = st.file_uploader(
        "Upload one or more craft images",
        type=["jpg", "jpeg", "png", "heic"],
        accept_multiple_files=True,
        key="uploader"
    )

    if not uploaded_files:
        return

    cols = st.columns(4)
    saved_items: List[Dict[str, str]] = []
    errors = []

    # Optional fields to seed generated content
    suggested_title = st.text_input("Optional: Global title to apply to all uploads (leave blank for auto)", value="")
    suggested_price = st.text_input("Optional: Suggested price (INR)", value="")

    for idx, uf in enumerate(uploaded_files):
        with cols[idx % 4]:
            try:
                raw = uf.read()
                valid, err = _validate_image_bytes(uf.name, raw)
                if valid:
                    img = Image.open(io.BytesIO(raw)).convert("RGB")
                    st.image(img, use_column_width=True, caption=uf.name)
                    path = _save_temp_file_bytes(raw, uf.name)
                    craft_id = _stable_craft_id_from_bytes(raw, uf.name)
                    # Build canonical entry shape for batch helper
                    saved_items.append({"path": path, "craft_id": craft_id, "name": uf.name})
                else:
                    st.error(err)
                    errors.append(err)
            except Exception as e:
                st.error(f"Cannot process {uf.name}: {e}")
                logger.exception("Failed processing upload %s: %s", uf.name, e)
                errors.append(str(e))

    if not saved_items:
        st.warning("No valid images to analyze.")
        return

    if st.button("Run AI Analysis", key="run_analysis"):
        with st.spinner("Analyzing..."):
            start = time.time()
            try:
                craft_analyzer = st.session_state.get("craft_analyzer")
                if not craft_analyzer:
                    st.error("Analyzer not initialized. Please restart the app.")
                    return

                # Ensure ExportManager exists in session if possible (non-fatal)
                if "export_manager" not in st.session_state or st.session_state.get("export_manager") is None:
                    try:
                        from app.api.export_manager import ExportManager
                        em = ExportManager()
                        if getattr(em, "is_ready", lambda: True)():
                            st.session_state["export_manager"] = em
                    except Exception as e:
                        logger.warning("ExportManager not available: %s", e)

                results = []
                # Prefer using the batch async helper if available.
                async_helper = st.session_state.get("analyze_images_async")
                if async_helper:
                    entries = [{"path": item["path"], "craft_id": item["craft_id"], "name": item["name"]} for item in saved_items]
                    try:
                        raw_results = async_helper(entries)
                        # normalize all results centrally
                        for meta_item, res in zip(saved_items, raw_results):
                            norm = _normalize_result(res, meta_item["craft_id"], meta_item["path"])
                            if suggested_title:
                                norm.setdefault("content", {})["title"] = suggested_title
                            if suggested_price:
                                norm.setdefault("market", {})["suggested_price"] = suggested_price
                            results.append(norm)
                    except Exception as e:
                        logger.exception("Batch async analysis failed: %s", e)
                        raw_results = None

                # if batch helper not available or failed, fallback to per-file synchronous calls
                if not results:
                    for meta in saved_items:
                        path = meta["path"]
                        craft_id = meta["craft_id"]
                        try:
                            res = run_coroutine_in_new_loop(craft_analyzer.analyze_craft_photo(path, craft_id=craft_id))
                            norm = _normalize_result(res, craft_id, path)
                            if suggested_title:
                                norm.setdefault("content", {})["title"] = suggested_title
                            if suggested_price:
                                norm.setdefault("market", {})["suggested_price"] = suggested_price
                            results.append(norm)
                        except Exception as e:
                            logger.exception("Analysis failed for %s: %s", path, e)
                            results.append({
                                "status": "failed",
                                "craft_id": craft_id,
                                "request_id": None,
                                "image_path": path,
                                "image_filename": Path(path).name,
                                "error": str(e)
                            })

                # Save normalized results into session and navigate to results
                st.session_state.craft_data_list = results
                elapsed = time.time() - start
                st.success(f"Analysis completed in {elapsed:.2f}s — {len(results)} item(s).")
                st.session_state["page"] = "Results"
                st.rerun()
            except Exception as e:
                logger.exception("Analysis run failed: %s", e)
                st.error(f"Analysis failed: {e}")

