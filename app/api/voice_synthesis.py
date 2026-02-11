# app/api/voice_synthesis.py
"""
Voice Synthesis adapter for CraftConnect (production-polished).

Exposes:
  - async def text_to_speech(text: str, craft_id: str = "auto", lang: str = "en") -> Optional[str]
  - def synthesize_text_to_file(text: str, craft_id: str = "auto", lang: str = "en") -> Optional[str]
  - def tts_cache_path(text: str, craft_id: str = "auto", lang: str = "en") -> pathlib.Path

Features:
- Recommended voice mapping
- Deterministic caching (sha256)
- Chunking, combining (pydub fallback)
- Fallback audio selection from data/fallback_audio/*
- Atomic writes and JSONL logging
- Safe sync wrapper usable from UI/agent code
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

# Logging / paths
logger = logging.getLogger("voice_synthesis")
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(ch)
logger.setLevel(os.getenv("VOICE_LOG_LEVEL", "INFO"))

ROOT = Path.cwd()
CACHE_DIR = ROOT / "data" / "audio_cache"
OUTPUT_DIR = ROOT / "data" / "audio_outputs"
FALLBACK_DIR = ROOT / "data" / "fallback_audio"
LOG_DIR = ROOT / "logs"

LOG_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FALLBACK_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "voice_synthesis.jsonl"

# Optional dependencies
try:
    from google.cloud import texttospeech  # type: ignore
    TTS_CLIENT_AVAILABLE = True
except Exception:
    texttospeech = None
    TTS_CLIENT_AVAILABLE = False

try:
    import edge_tts  # type: ignore
    EDGE_TTS_AVAILABLE = True
except Exception:
    edge_tts = None
    EDGE_TTS_AVAILABLE = False

try:
    from pydub import AudioSegment  # type: ignore
    PYDUB_AVAILABLE = True
except Exception:
    AudioSegment = None
    PYDUB_AVAILABLE = False

# Sentence tokenizer lightweight fallback
# Issue 48, 58: Don't download at import time, lazy-init instead
try:
    import nltk  # type: ignore
    from nltk.tokenize import sent_tokenize  # type: ignore
    SENT_TOKENIZE_AVAILABLE = True
    _NLTK_PUNKT_DOWNLOADED = False
except Exception:
    nltk = None
    sent_tokenize = None
    SENT_TOKENIZE_AVAILABLE = False
    _NLTK_PUNKT_DOWNLOADED = True  # Don't try to download if nltk missing

def _ensure_nltk_data():
    """Lazy download nltk punkt data on first use."""
    global _NLTK_PUNKT_DOWNLOADED
    if not _NLTK_PUNKT_DOWNLOADED and nltk is not None:
        try:
            nltk.download("punkt", quiet=True)
            nltk.download("punkt_tab", quiet=True)
        except Exception:
            pass
        _NLTK_PUNKT_DOWNLOADED = True

# Crypto optional (not required)
try:
    from cryptography.fernet import Fernet  # type: ignore
    HAS_CRYPTO = True
except Exception:
    Fernet = None
    HAS_CRYPTO = False

# Config
MAX_SECONDS_PER_SEGMENT = int(os.getenv("VOICE_MAX_SEGMENT_SECONDS", "45"))
WORDS_PER_SECOND = float(os.getenv("VOICE_WORDS_PER_SEC", "2.3"))
API_CONCURRENCY = int(os.getenv("VOICE_API_CONCURRENCY", "3"))
ENCRYPTION_ENABLED = os.getenv("VOICE_ENCRYPTION", "0") in ("1", "true", "yes") and HAS_CRYPTO

API_SEMAPHORE = asyncio.Semaphore(API_CONCURRENCY)

# Edge TTS voice mapping (free, unlimited)
EDGE_TTS_VOICES = {
    "en": "en-IN-NeerjaNeural",  # Indian English
    "hi": "hi-IN-SwaraNeural",   # Hindi
    "kn": "kn-IN-GaganNeural",   # Kannada
    "ta": "ta-IN-PallaviNeural", # Tamil
    "bn": "bn-IN-BashkarNeural", # Bengali
    "te": "te-IN-ShrutiNeural",  # Telugu
    "mr": "mr-IN-AarohiNeural",  # Marathi
}

# Google Cloud TTS voices (fallback)
RECOMMENDED_VOICES = {
    "en": ["en-US-Wavenet-D", "en-US-Wavenet-C", "en-US-Standard-B"],
    "hi": ["hi-IN-Wavenet-A", "hi-IN-Standard-A"],
    "kn": ["kn-IN-Wavenet-A", "kn-IN-Standard-A"],
    "ta": ["ta-IN-Wavenet-A", "ta-IN-Standard-A"],
    "bn": ["bn-IN-Wavenet-A", "bn-IN-Standard-A"],
    "mr": ["mr-IN-Wavenet-A"],
    "te": ["te-IN-Wavenet-A"],
    "gu": ["gu-IN-Wavenet-A"],
    "ml": ["ml-IN-Wavenet-A"],
    "pa": ["pa-IN-Wavenet-A"],
}

# Fallback audio mapping (files should be placed under data/fallback_audio/)
LANG_FALLBACK_MAP = {
    "en": "en_default.mp3",
    "hi": "hi_default.mp3",
    "kn": "kn_default.mp3",
    "ta": "ta_default.mp3",
    "bn": "bn_default.mp3",
}

# Utilities
def _sanitize_text(text: str) -> str:
    if not text:
        return ""
    safe = re.sub(r"[^\x09\x0A\x0D\x20-\x7E\u0900-\u097F\u0C80-\u0CFF]+", " ", text)
    return re.sub(r"\s+", " ", safe).strip()

def _hash_key(text: str, craft_id: str, lang: str) -> str:
    h = hashlib.sha256(f"{lang}|{craft_id}|{text}".encode("utf-8")).hexdigest()
    return h[:20]

def _estimate_seconds_from_text(text: str) -> float:
    words = len(text.split())
    return max(1.0, words / WORDS_PER_SECOND)

def _split_into_segments(text: str, max_words: Optional[int] = None) -> list:
    if not text:
        return []
    # Issue 48, 58: Lazy-init nltk data
    if SENT_TOKENIZE_AVAILABLE:
        _ensure_nltk_data()
        try:
            sentences = sent_tokenize(text)
        except Exception:
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    else:
        sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    if not sentences:
        return [text]
    max_words = max_words or int(MAX_SECONDS_PER_SEGMENT * WORDS_PER_SECOND)
    segments = []
    cur = []
    cur_words = 0
    for s in sentences:
        w = len(s.split())
        if cur and (cur_words + w > max_words):
            segments.append(" ".join(cur).strip())
            cur = []
            cur_words = 0
        cur.append(s)
        cur_words += w
    if cur:
        segments.append(" ".join(cur).strip())
    return [seg for seg in segments if seg]

def _rotate_log_if_needed():
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 5_000_000:
            ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
            rotated = LOG_FILE.with_name(f"voice_synthesis_{ts}.jsonl")
            LOG_FILE.rename(rotated)
    except Exception:
        logger.exception("rotate log failed")

def _log(entry: Dict[str, Any]) -> None:
    try:
        _rotate_log_if_needed()
        with open(LOG_FILE, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    except Exception:
        logger.exception("Failed writing log entry")

def _atomic_move(tmp_path: Path, final_path: Path) -> None:
    final_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if final_path.exists():
            final_path.unlink()
        shutil.move(str(tmp_path), str(final_path))
    except Exception:
        try:
            shutil.copy2(str(tmp_path), str(final_path))
        except Exception:
            logger.exception("atomic move/copy failed")

# Core synthesizer
class VoiceSynthesizer:
    def __init__(self, output_dir: Optional[str] = None, encryption: bool = ENCRYPTION_ENABLED):
        self.output_dir = Path(output_dir or OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.encryption = bool(encryption) and HAS_CRYPTO
        self._cipher = None
        if self.encryption:
            key_path = Path("voice_key.key")
            if key_path.exists():
                self._key = key_path.read_bytes()
            else:
                self._key = Fernet.generate_key()
                key_path.write_bytes(self._key)
            self._cipher = Fernet(self._key)

        self._client = None
        if TTS_CLIENT_AVAILABLE:
            try:
                self._client = texttospeech.TextToSpeechClient()
            except Exception:
                logger.exception("Failed to init Google TextToSpeech client")
                self._client = None

    def _maybe_encrypt(self, file_path: Path) -> None:
        if not self.encryption or not self._cipher:
            return
        try:
            data = file_path.read_bytes()
            enc = self._cipher.encrypt(data)
            file_path.write_bytes(enc)
        except Exception:
            logger.exception("Encryption failed for %s", file_path)

    def _choose_voice(self, lang: str) -> str:
        """Choose voice for Google Cloud TTS (fallback)."""
        choices = RECOMMENDED_VOICES.get(lang) or RECOMMENDED_VOICES.get("en", [])
        if self._client:
            try:
                available = self._client.list_voices().voices
                names = [v.name for v in available]
                for c in choices:
                    if c in names:
                        return c
                for v in available:
                    if v.language_codes and any(lang in code for code in v.language_codes):
                        return v.name
            except Exception:
                logger.debug("Could not list voices from client; using recommended list")
        return choices[0] if choices else "en-US-Standard-B"

    def _get_edge_voice(self, lang: str) -> str:
        """Get Edge TTS voice for language."""
        return EDGE_TTS_VOICES.get(lang, EDGE_TTS_VOICES["en"])

    async def _synthesize_segment_with_edge(self, segment: str, lang: str, tmp_out: Path) -> Dict[str, Any]:
        """Synthesize using Edge TTS (free, unlimited)."""
        if not EDGE_TTS_AVAILABLE:
            return {"_error": "edge_tts_unavailable"}
        try:
            voice = self._get_edge_voice(lang)
            communicate = edge_tts.Communicate(segment, voice)
            await communicate.save(str(tmp_out))
            return {"success": True}
        except Exception as e:
            logger.exception("Edge TTS synthesis failed")
            return {"_error": str(e)}


    async def _synthesize_segment_with_google(self, segment: str, voice_name: str, tmp_out: Path) -> Dict[str, Any]:
        """Synthesize using Google Cloud TTS (fallback)."""
        if not self._client:
            return {"_error": "tts_client_unavailable"}
        def _sync_call():
            try:
                input_text = texttospeech.SynthesisInput(text=segment)
                language_code = "-".join(voice_name.split("-")[:2]) if "-" in voice_name else voice_name
                voice_params = texttospeech.VoiceSelectionParams(language_code=language_code, name=voice_name)
                audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3, sample_rate_hertz=24000)
                resp = self._client.synthesize_speech(input=input_text, voice=voice_params, audio_config=audio_config)
                with open(tmp_out, "wb") as fh:
                    fh.write(resp.audio_content)
                return {"success": True}
            except Exception as e:
                return {"_error": str(e)}
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, _sync_call)

    async def _synthesize_segment(self, segment: str, lang: str, tmp_out: Path) -> Dict[str, Any]:
        """Synthesize segment using available provider (Edge TTS first, then Google Cloud TTS)."""
        # Try Edge TTS first (free, unlimited)
        if EDGE_TTS_AVAILABLE:
            result = await self._synthesize_segment_with_edge(segment, lang, tmp_out)
            if result.get("success"):
                logger.debug("Synthesized with Edge TTS")
                return result
            logger.warning("Edge TTS failed, falling back to Google Cloud TTS")
        
        # Fallback to Google Cloud TTS
        if self._client:
            voice_name = self._choose_voice(lang)
            result = await self._synthesize_segment_with_google(segment, voice_name, tmp_out)
            if result.get("success"):
                logger.debug("Synthesized with Google Cloud TTS")
                return result
        
        return {"_error": "no_tts_provider_available"}


    async def synthesize(self, text: str, craft_id: str = "auto", lang: str = "en") -> Dict[str, Any]:
        text = _sanitize_text(text)
        if not text:
            return {"_error": "empty_text"}

        key = _hash_key(text, craft_id, lang)
        out_file = self.output_dir / f"{craft_id}_{lang}_{key}.mp3"

        if out_file.exists():
            _log({"event": "cache_hit", "craft_id": craft_id, "lang": lang, "file": str(out_file), "key": key, "ts": datetime.utcnow().isoformat()})
            return {"success": True, "file": str(out_file), "note": "cache_hit"}

        est_sec = _estimate_seconds_from_text(text)
        segments = [text] if est_sec <= MAX_SECONDS_PER_SEGMENT else _split_into_segments(text, max_words=int(MAX_SECONDS_PER_SEGMENT * WORDS_PER_SECOND))

        tmp_files = []
        async with API_SEMAPHORE:
            for idx, seg in enumerate(segments):
                tmp_fd, tmp_path = tempfile.mkstemp(suffix=".mp3", prefix=f"tts_{key}_{idx}_")
                os.close(tmp_fd)
                tmp_path = Path(tmp_path)
                tmp_files.append(tmp_path)

                # Use unified synthesis method (Edge TTS first, then Google Cloud TTS)
                res = await self._synthesize_segment(seg, lang, tmp_path)
                if res.get("success"):
                    continue
                else:
                    logger.warning("Segment synth failed: %s", res.get("_error"))
                    for tf in tmp_files:
                        try:
                            tf.unlink(missing_ok=True)
                        except Exception:
                                pass
                        _log({"event": "synthesis_failed", "error": res.get("_error"), "craft_id": craft_id, "lang": lang, "key": key, "ts": datetime.utcnow().isoformat()})
                    return await self._use_fallback_audio(lang, craft_id)


        final_tmp_fd, final_tmp_path = tempfile.mkstemp(suffix=".mp3", prefix=f"tts_final_{key}_")
        os.close(final_tmp_fd)
        final_tmp_path = Path(final_tmp_path)

        try:
            if PYDUB_AVAILABLE:
                combined = AudioSegment.empty()
                for tf in tmp_files:
                    seg_audio = AudioSegment.from_file(tf)
                    seg_audio = seg_audio.set_frame_rate(24000).set_channels(1)
                    combined += seg_audio
                combined.export(final_tmp_path, format="mp3", bitrate="64k")
            else:
                with open(final_tmp_path, "wb") as fout:
                    for tf in tmp_files:
                        with open(tf, "rb") as fin:
                            fout.write(fin.read())
        except Exception as e:
            logger.exception("Combining segments failed: %s", e)
            for tf in tmp_files:
                try:
                    tf.unlink(missing_ok=True)
                except Exception:
                    pass
            try:
                final_tmp_path.unlink(missing_ok=True)
            except Exception:
                pass
            return await self._use_fallback_audio(lang, craft_id)

        for tf in tmp_files:
            try:
                tf.unlink(missing_ok=True)
            except Exception:
                pass

        try:
            _atomic_move(final_tmp_path, out_file)
        except Exception:
            try:
                shutil.copy2(str(final_tmp_path), str(out_file))
                final_tmp_path.unlink(missing_ok=True)
            except Exception:
                logger.exception("Failed to move final audio to output dir")

        if self.encryption and self._cipher:
            try:
                data = out_file.read_bytes()
                enc = self._cipher.encrypt(data)
                out_file.write_bytes(enc)
            except Exception:
                logger.exception("Failed to encrypt output audio")

        duration = _estimate_seconds_from_text(text)
        # Issue 47, 57: Track provider/voice safely to avoid NameError
        provider_used = "edge_tts" if EDGE_TTS_AVAILABLE else ("google_tts" if self._client else "unknown")
        voice_used = self._get_edge_voice(lang) if EDGE_TTS_AVAILABLE else (self._choose_voice(lang) if self._client else "unknown")
        entry = {
            "event": "synthesis_success",
            "craft_id": craft_id,
            "lang": lang,
            "provider": provider_used,
            "voice": voice_used,
            "file": str(out_file),
            "key": key,
            "duration_est": round(duration, 2),
            "ts": datetime.utcnow().isoformat(),
        }
        _log(entry)
        return {"success": True, "file": str(out_file), "duration": duration}

    async def _use_fallback_audio(self, lang: str, craft_id: str) -> Dict[str, Any]:
        fb_name = LANG_FALLBACK_MAP.get(lang, LANG_FALLBACK_MAP.get("en"))
        fb = FALLBACK_DIR / fb_name
        if fb.exists():
            _log({"event": "fallback_used", "craft_id": craft_id, "lang": lang, "file": str(fb), "ts": datetime.utcnow().isoformat()})
            return {"success": True, "file": str(fb), "note": "fallback_used"}
        fb2 = FALLBACK_DIR / LANG_FALLBACK_MAP.get("en", "en_default.mp3")
        if fb2.exists():
            _log({"event": "fallback_used_en", "craft_id": craft_id, "lang": lang, "file": str(fb2), "ts": datetime.utcnow().isoformat()})
            return {"success": True, "file": str(fb2), "note": "fallback_used_en"}
        return {"_error": "no_fallback_audio", "lang": lang}

# Module-level singleton
_instance: Optional[VoiceSynthesizer] = None

def _get_instance() -> VoiceSynthesizer:
    global _instance
    if _instance is None:
        _instance = VoiceSynthesizer()
    return _instance

# Async convenience
async def text_to_speech(text: str, craft_id: str = "auto", lang: str = "en") -> Optional[str]:
    try:
        synth = _get_instance()
        res = await synth.synthesize(text, craft_id=craft_id, lang=lang)
        if isinstance(res, dict) and res.get("success"):
            return res.get("file")
        logger.warning("text_to_speech failed: %s", res)
        return None
    except Exception:
        logger.exception("text_to_speech wrapper error")
        return None

# Sync convenience - safe to call from normal scripts and Streamlit main thread.
def synthesize_text_to_file(text: str, craft_id: str = "auto", lang: str = "en", timeout: Optional[int] = None) -> Optional[str]:
    """
    Synchronous wrapper. If called inside a running event loop (rare in Streamlit),
    it will dispatch the synth in a separate thread to avoid asyncio.run errors.
    Returns file path string or None.
    """
    try:
        text = _sanitize_text(text)
        if not text:
            return None

        out_path = Path(tts_cache_path(text, craft_id, lang))
        if out_path.exists():
            return str(out_path)

        # If there's no running loop, use asyncio.run
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # run in separate thread
            def _task():
                return asyncio.run(_get_instance().synthesize(text, craft_id=craft_id, lang=lang))
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(_task)
                res = fut.result(timeout=timeout)
        else:
            res = asyncio.run(_get_instance().synthesize(text, craft_id=craft_id, lang=lang))
        if isinstance(res, dict) and res.get("success"):
            return res.get("file")
        # fallback to local fallback audio if present
        fb_name = LANG_FALLBACK_MAP.get(lang, LANG_FALLBACK_MAP.get("en"))
        fb = FALLBACK_DIR / fb_name
        if fb.exists():
            return str(fb)
        return None
    except Exception:
        logger.exception("synthesize_text_to_file failed")
        return None

def tts_cache_path(text: str, craft_id: str = "auto", lang: str = "en") -> str:
    key = _hash_key(_sanitize_text(text), craft_id or "auto", lang or "en")
    return str(Path(OUTPUT_DIR) / f"{craft_id}_{lang}_{key}.mp3")

# Adapter class for async usage
class VoiceSynthesis:
    def __init__(self, output_dir: Optional[str] = None, encryption: Optional[bool] = None):
        try:
            if output_dir:
                self.impl = VoiceSynthesizer(output_dir=output_dir, encryption=(ENCRYPTION_ENABLED if encryption is None else encryption))
            else:
                self.impl = _get_instance()
            logger.info("VoiceSynthesis adapter ready (TTS client available=%s, pydub=%s)", TTS_CLIENT_AVAILABLE, PYDUB_AVAILABLE)
        except Exception:
            logger.exception("VoiceSynthesis adapter init failed")
            self.impl = None

    async def generate_voice(self, text: str, lang: str = "en", craft_id: Optional[str] = None) -> Optional[str]:
        if not self.impl:
            logger.warning("VoiceSynthesis impl unavailable")
            return None
        cid = craft_id or "auto"
        try:
            r = await self.impl.synthesize(text, craft_id=cid, lang=lang)
            if isinstance(r, dict) and r.get("success"):
                return r.get("file")
            return None
        except Exception:
            logger.exception("generate_voice error")
            return None

# CLI quick test
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Test voice_synthesis module")
    parser.add_argument("text", help="Text to synthesize (wrap in quotes)")
    parser.add_argument("--lang", default="en", help="Language code (en/hi/kn/ta/bn etc.)")
    parser.add_argument("--craft", default="demo", help="Craft id to include in cache key")
    args = parser.parse_args()

    def _demo():
        print("TTS client available:", TTS_CLIENT_AVAILABLE)
        p = synthesize_text_to_file(args.text, craft_id=args.craft, lang=args.lang)
        if p:
            print("Generated audio at:", p)
        else:
            print("Synthesis failed; check logs and fallback audio.")

    _demo()
