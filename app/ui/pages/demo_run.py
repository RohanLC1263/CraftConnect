# app/ui/pages/demo_run.py
"""
Streamlit demo page for CraftConnect — unified demo flow with automatic sample discovery.
Usage:
    streamlit run app/ui/pages/demo_run.py
"""

import streamlit as st
import os
import zipfile
import io
from pathlib import Path
from typing import List

# Import orchestrator
try:
    from app.orchestrator.heritage_pipeline import run_heritage_pipeline
except Exception as e:
    run_heritage_pipeline = None
    # We'll still allow UI to load — show a helpful message in the page.

APP_ROOT = Path.cwd()
EXPORTS = APP_ROOT / "data" / "exports"
AUDIO_OUT = APP_ROOT / "data" / "audio_outputs"
SAMPLE_DIR = APP_ROOT / "assets" / "demo_crafts"

st.set_page_config(page_title="CraftConnect — Demo Run", layout="wide")

def zip_package_files(paths: List[str], zip_name: str = "craft_package.zip") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            p = Path(p)
            if p.exists():
                z.write(p, arcname=p.name)
    buf.seek(0)
    return buf.read()

def show_package_ui(result: dict):
    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        st.subheader("Image")
        if result.get("image_path"):
            st.image(result["image_path"], use_column_width=True)
        st.markdown("**Palette**")
        palette = result.get("palette") or {}
        if isinstance(palette, dict) and palette:
            st.write(palette)
        else:
            st.write("N/A")

    with col2:
        st.subheader("Cultural Story")
        st.write(result.get("content", {}).get("story", "—"))
        st.markdown("**Market Description**")
        st.write(result.get("content", {}).get("description", "—"))
        # Play audio
        tts = result.get("tts_path")
        if tts and Path(tts).exists():
            st.audio(str(tts))
        else:
            st.info("TTS not available for this run.")

    with col3:
        st.subheader("Authenticity")
        auth = result.get("authenticity", {})
        score = auth.get("score", "N/A")
        st.metric(label="Authenticity Score", value=str(score))
        st.markdown("**Reasons**")
        for r in auth.get("reasons", []):
            st.write("•", r)
        st.markdown("**Pricing Suggestions**")
        pricing = result.get("pricing", {})
        st.write(pricing)
        st.markdown("**Fusion Suggestions**")
        for f in result.get("content", {}).get("fusion_suggestions", []) or result.get("fusion_suggestions", []):
            st.write("•", f)

    st.markdown("---")
    cols = st.columns(3)
    if cols[0].button("Download package (ZIP)"):
        paths = []
        if result.get("export_path"):
            paths.append(result["export_path"])
        if result.get("tts_path"):
            paths.append(result["tts_path"])
        if result.get("reel_path"):
            paths.append(result["reel_path"])
        unified_json = (EXPORTS / f"{result.get('craft_id')}_unified.json")
        if unified_json.exists():
            paths.append(str(unified_json))
        if not paths:
            st.warning("No exportable files found.")
        else:
            zip_bytes = zip_package_files(paths)
            st.download_button("Download ZIP", data=zip_bytes, file_name=f"{result.get('craft_id')}_package.zip")

    if cols[1].button("Regenerate Reel (force)"):
        if run_heritage_pipeline is None:
            st.error("Orchestrator not available.")
        else:
            with st.spinner("Regenerating reel..."):
                r = run_heritage_pipeline(result.get("image_path"), lang="en", force=True)
            st.success("Reel regenerated.")
            st.experimental_rerun()

    if cols[2].button("Export Amazon/Etsy JSONs"):
        ep = result.get("export_path")
        if ep and Path(ep).exists():
            st.download_button("Download JSON", data=Path(ep).read_bytes(), file_name=Path(ep).name)
        else:
            st.warning("No export file found. Run the pipeline first.")


def list_sample_images(sample_dir: Path) -> List[Path]:
    if not sample_dir.exists():
        return []
    imgs = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        imgs.extend(list(sample_dir.glob(ext)))
    # sort for deterministic order
    imgs = sorted(imgs, key=lambda p: p.name)
    return imgs


# Page
st.title("CraftConnect — Heritage → Digital Demo")
st.markdown("Upload a craft image (phone photo) or pick a sample image to generate a full digital package.")

# show sample images if available
sample_images = list_sample_images(SAMPLE_DIR)
selected_sample = None
if sample_images:
    st.markdown("### Sample images (click to select)")
    # Display thumbnails in a row
    cols = st.columns(len(sample_images))
    for i, img_path in enumerate(sample_images):
        with cols[i]:
            if st.button(f"Use sample: {img_path.name}", key=f"sample_{i}"):
                selected_sample = str(img_path)
            st.image(str(img_path), use_column_width=True, caption=img_path.name)

uploaded = st.file_uploader("Or upload a craft image", type=["jpg", "jpeg", "png"])

# If user selected a sample, prefer it; else uploaded file
image_path = None
if selected_sample:
    image_path = selected_sample
elif uploaded:
    local_path = "temp_upload.jpg"
    with open(local_path, "wb") as f:
        f.write(uploaded.read())
    image_path = local_path
else:
    st.info("Either upload a photo or select one of the samples above.")

# Analyze button
if image_path and st.button("Analyze & Generate Package"):
    if run_heritage_pipeline is None:
        st.error("Orchestrator function is missing (app/orchestrator/heritage_pipeline.py). Please add it.")
    else:
        with st.spinner("Running pipeline (vision → content → authenticity → pricing → TTS → reel)..."):
            try:
                result = run_heritage_pipeline(image_path, lang="hi", market="in")
                st.success("Pipeline completed.")
                show_package_ui(result)
            except Exception as e:
                st.exception(e)

# helpful footer
st.markdown("---")
st.markdown("**Pro tip:** Place 3 sample images in `assets/demo_crafts/` named descriptively (e.g., `rajasthan_pottery.jpg`) to use the sample buttons during your demo.")
