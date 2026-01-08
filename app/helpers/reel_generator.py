# app/helpers/reel_generator.py
"""
Reel generator (production-polished).

Creates 15-30s MP4 reels using MoviePy (preferred) with an audio track and text overlays.
Falls back to GIF creation (Pillow + imageio) if MoviePy or ffmpeg not available.

Usage:
    from app.helpers.reel_generator import make_reel
    path = make_reel("assets/demo_crafts/demo1.jpg", "data/audio_outputs/demo1.mp3", ["Title line", "Short line"], duration=20)
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import tempfile
import time
from pathlib import Path
from typing import List, Optional, Tuple

# Export path
EXPORT_DIR = Path.cwd() / "data" / "exports" / "reels"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("reel_generator")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

# Optional heavy deps
try:
    from moviepy.editor import (
        AudioFileClip,
        CompositeVideoClip,
        ImageClip,
        TextClip,
    )
    from moviepy.video.fx.resize import resize as mp_resize  # type: ignore
    from moviepy.video.fx.crop import crop as mp_crop  # type: ignore
    MOVIEPY_AVAILABLE = True
except Exception:
    MOVIEPY_AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont
    import imageio
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

import os
from shutil import which

FFMPEG_AVAILABLE = which("ffmpeg") is not None


# -------------------------
# Helpers
# -------------------------
def _make_name(base: str) -> str:
    ts = int(time.time())
    h = hashlib.sha1(base.encode("utf-8")).hexdigest()[:8]
    return f"{base}_{ts}_{h}"


def _atomic_move(temp_path: Path, final_path: Path) -> None:
    final_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if final_path.exists():
            final_path.unlink()
        shutil.move(str(temp_path), str(final_path))
    except Exception as e:
        logger.exception("Atomic move failed: %s", e)
        raise


def _choose_text_colors(palette: Optional[List[str]] = None) -> Tuple[str, str]:
    # returns (text_color, bg_color_with_alpha)
    try:
        if not palette:
            return "#FFFFFF", "#00000088"
        bg = palette[0]
        bg = bg if bg.startswith("#") else "#000000"
        # simple brightness test
        hexc = bg.lstrip("#")
        if len(hexc) >= 6:
            r = int(hexc[0:2], 16)
            g = int(hexc[2:4], 16)
            b = int(hexc[4:6], 16)
            bright = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            text = "#000000" if bright > 0.6 else "#FFFFFF"
            return text, (bg + "CC")  # semi-opaque bg
    except Exception:
        logger.debug("Color pick fallback")
    return "#FFFFFF", "#00000088"


def _ken_burns_clip(image_path: str, duration: int, target_w: int = 720):
    """
    Produce a MoviePy ImageClip with a gentle pan+zoom (Ken Burns) effect resized to width=target_w
    """
    clip = ImageClip(image_path).set_duration(duration)
    # resize preserving aspect ratio
    if clip.w != target_w:
        clip = clip.resize(width=target_w)
    # apply subtle zoom-in: start 1.02 -> end 1.08
    try:
        # MoviePy doesn't have a one-line ken burns, simulate by resizing and cropping progressively via lambda
        def zoom(get_frame, t):
            return get_frame(t)
        # Use resize/transform by lambda for simple scale transform
        start_scale = 1.02
        end_scale = 1.08
        def make_frame(t):
            frame = clip.get_frame(t)
            return frame
        # A simpler approach: use resize with lambda to change size over time
        clip = clip.fx(mp_resize, lambda t: start_scale + (end_scale - start_scale) * (t / duration))
        # optionally crop a little to keep subject centered (MoviePy can crop by center)
    except Exception:
        logger.debug("Ken Burns simple zoom fallback used")
    return clip


# -------------------------
# Main function
# -------------------------
def make_reel(
    image_path: str,
    audio_path: Optional[str] = None,
    text_lines: Optional[List[str]] = None,
    duration: int = 20,
    palette: Optional[List[str]] = None,
) -> str:
    """
    Create a 15-30s reel and return the final file path (mp4 preferred).

    Args:
      image_path: source image path
      audio_path: optional narration mp3 path
      text_lines: overlay lines (max 3)
      duration: target duration in seconds (clamped to 15..30)
      palette: optional color palette (hex strings)

    Returns:
      str: path to generated file (mp4 or gif)

    Raises:
      RuntimeError on failure.
    """
    duration = max(15, min(30, int(duration or 20)))
    base = f"reel_{Path(image_path).stem}_{duration}s"
    out_name = _make_name(base)
    mp4_final = EXPORT_DIR / (out_name + ".mp4")
    gif_final = EXPORT_DIR / (out_name + ".gif")

    text_lines = (text_lines or [])[:3]
    text_block = "\n".join([str(t) for t in text_lines if t])

    # Prefer MoviePy + ffmpeg
    if MOVIEPY_AVAILABLE and FFMPEG_AVAILABLE:
        tmp_dir = Path(tempfile.mkdtemp(prefix="reel_tmp_"))
        tmp_file = tmp_dir / (out_name + ".mp4")
        clip = None
        audio_clip = None
        try:
            logger.info("Reel: using MoviePy for %s", image_path)
            clip = _ken_burns_clip(image_path, duration, target_w=720)
            # overlay text if provided
            if text_block:
                text_color, bg_color = _choose_text_colors(palette)
                # try TextClip with method="caption" for automatic wrapping
                try:
                    txt_clip = TextClip(
                        text_block,
                        fontsize=34,
                        font="Arial-Bold",
                        method="caption",
                        size=(int(clip.w * 0.9), None),
                        align="center",
                    ).set_duration(duration)
                except Exception:
                    # fallback font/size
                    txt_clip = TextClip(text_block, fontsize=28, method="caption", size=(int(clip.w * 0.9), None), align="center").set_duration(duration)

                # position near bottom and add semi-transparent box effect by render order (common approach)
                txt_clip = txt_clip.set_pos(("center", clip.h - txt_clip.h - 20))
                # Composite
                comp = CompositeVideoClip([clip, txt_clip.set_start(0)])
            else:
                comp = CompositeVideoClip([clip])

            # audio handling
            if audio_path and Path(audio_path).exists():
                try:
                    audio_clip = AudioFileClip(str(audio_path))
                    # trim/pad audio to duration
                    if audio_clip.duration > duration:
                        audio_clip = audio_clip.subclip(0, duration)
                    comp = comp.set_audio(audio_clip)
                except Exception as e:
                    logger.warning("Failed to load audio (%s): %s", audio_path, e)

            # write video
            logger.info("Writing video to temporary file %s", tmp_file)
            comp.write_videofile(
                str(tmp_file),
                fps=24,
                codec="libx264",
                audio_codec="aac",
                threads=2,
                preset="medium",
                ffmpeg_params=["-movflags", "+faststart"],
                verbose=False,
                logger=None,
            )
            # atomic move to final location
            _atomic_move(tmp_file, mp4_final)
            logger.info("Reel generated: %s", mp4_final)
            return str(mp4_final)
        except Exception as e:
            logger.exception("MoviePy path failed, will try GIF fallback: %s", e)
            # cleanup and continue to GIF fallback
            try:
                if clip:
                    clip.close()
            except Exception:
                pass
            try:
                if audio_clip:
                    audio_clip.close()
            except Exception:
                pass
            try:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            except Exception:
                pass

    # GIF fallback with PIL + imageio
    if PIL_AVAILABLE:
        tmp_dir = Path(tempfile.mkdtemp(prefix="reel_tmp_"))
        tmp_file = tmp_dir / (out_name + ".gif")
        try:
            logger.info("Reel: GIF fallback using Pillow/imageio for %s", image_path)
            img = Image.open(image_path).convert("RGBA")
            w, h = img.size
            # font
            try:
                font = ImageFont.truetype("arial.ttf", 26)
            except Exception:
                font = ImageFont.load_default()
            frames = []
            repeats = max(6, duration // 2)
            text_color, bg_color = _choose_text_colors(palette)
            for i in range(repeats):
                frame = img.copy()
                draw = ImageDraw.Draw(frame, "RGBA")
                box_h = int(h * 0.22)
                margin = 12
                x0, y0 = margin, h - box_h - margin
                x1, y1 = w - margin, h - margin
                draw.rectangle([x0, y0, x1, y1], fill=(0, 0, 0, 160))
                if text_block:
                    draw.multiline_text((x0 + 10, y0 + 8), text_block, fill=(255, 255, 255, 255), font=font)
                frames.append(frame.convert("P", palette=Image.ADAPTIVE))
            imageio.mimsave(str(tmp_file), frames, duration=duration / max(1, len(frames)))
            _atomic_move(tmp_file, gif_final)
            shutil.rmtree(tmp_dir, ignore_errors=True)
            logger.info("GIF reel generated: %s", gif_final)
            return str(gif_final)
        except Exception as e:
            logger.exception("GIF fallback failed: %s", e)
            try:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            except Exception:
                pass

    raise RuntimeError("No available method to generate a reel. Install moviepy + ffmpeg or pillow + imageio.")


# quick CLI test
if __name__ == "__main__":
    import sys
    import json
    if len(sys.argv) < 2:
        print("Usage: python reel_generator.py <image_path> [audio_path]")
        sys.exit(1)
    img = sys.argv[1]
    aud = sys.argv[2] if len(sys.argv) > 2 else None
    try:
        out = make_reel(img, aud, ["Demo Title", "Short cultural hook"], duration=18)
        print("Generated:", out)
    except Exception as e:
        print("Failed:", e)
