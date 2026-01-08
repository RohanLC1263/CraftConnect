# app/helpers/tts_helper.py
from __future__ import annotations
import os
import hashlib
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("tts_helper")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(logging.INFO)

VOICE_OUTPUT_DIR = Path(os.getenv("VOICE_OUTPUT_DIR", "data/audio_outputs"))
VOICE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() in ("1", "true", "yes")
FALLBACK_AUDIO = Path(os.getenv("FALLBACK_AUDIO_PATH", "data/demo_samples/sample_audio.mp3"))

# Try Google Cloud TTS
try:
    from google.cloud import texttospeech  # type: ignore
    _GCP_TTS_AVAILABLE = True
except Exception:
    texttospeech = None  # type: ignore
    _GCP_TTS_AVAILABLE = False

def _hash_text_lang(text: str, lang: str) -> str:
    h = hashlib.sha1((text + "|" + lang).encode("utf-8")).hexdigest()
    return h

def synthesize_text_to_mp3(text: str, lang: str = "en-US", voice_name: Optional[str] = None) -> Path:
    """
    Returns path to MP3 file containing TTS audio.
    Uses Google Cloud Text-to-Speech when available and not in DEMO_MODE.
    Otherwise returns fallback audio path.
    """
    logger.info("synthesize_text_to_mp3: DEMO_MODE=%s text_len=%d", DEMO_MODE, len(text))
    if DEMO_MODE or not _GCP_TTS_AVAILABLE:
        logger.info("Using fallback demo audio for TTS")
        # copy fallback into output directory with deterministic name so UI can play it
        if FALLBACK_AUDIO.exists():
            out = VOICE_OUTPUT_DIR / f"fallback_{_hash_text_lang(text, lang)}.mp3"
            if not out.exists():
                try:
                    # attempt to copy fallback file
                    import shutil
                    shutil.copyfile(FALLBACK_AUDIO, out)
                except Exception as e:
                    logger.exception("Failed to copy fallback audio: %s", e)
                    # return fallback path even if copy failed
                    return FALLBACK_AUDIO
            return out
        else:
            logger.warning("No fallback audio at %s; returning empty Path", FALLBACK_AUDIO)
            return FALLBACK_AUDIO

    # Use real Google Cloud TTS
    try:
        client = texttospeech.TextToSpeechClient()
        synthesis_input = texttospeech.SynthesisInput(text=text)
        # Default voice if not provided
        voice = texttospeech.VoiceSelectionParams(
            language_code=lang,
            name=voice_name if voice_name else "en-US-Wavenet-D",
            ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL,
        )
        audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
        response = client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)
        out = VOICE_OUTPUT_DIR / f"tts_{_hash_text_lang(text, lang)}.mp3"
        with open(out, "wb") as f:
            f.write(response.audio_content)
        return out
    except Exception as e:
        logger.exception("GCP TTS failed: %s", e)
        # fallback to demo
        return synthesize_text_to_mp3(text, lang)
