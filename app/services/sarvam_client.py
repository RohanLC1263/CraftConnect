"""
Sarvam AI client for CraftConnect speech services.

This module owns all direct HTTP communication with api.sarvam.ai and
normalizes responses into shapes used by CraftConnect services.
Agents should call STTService/TTSService, not this client directly.
"""

import base64
import contextlib
import logging
import os
import wave
from pathlib import Path
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


SARVAM_LANG: dict[str, str] = {
    "hi": "hi-IN",
    "kn": "kn-IN",
    "en": "en-IN",
    "Hindi": "hi-IN",
    "Kannada": "kn-IN",
    "English": "en-IN",
}

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"

MAX_AUDIO_SECONDS = int(os.getenv("SARVAM_MAX_AUDIO_SECONDS", "30"))
TIMEOUT_SECONDS = int(os.getenv("SARVAM_TIMEOUT_SECONDS", "20"))


class SarvamClient:
    """Thin async HTTP client for Sarvam STT, TTS, and future translation."""

    def __init__(self):
        self.api_key: Optional[str] = os.getenv("SARVAM_API_KEY")
        self._stt_enabled = os.getenv("SARVAM_STT_ENABLED", "true").lower() == "true"
        self._tts_enabled = os.getenv("SARVAM_TTS_ENABLED", "true").lower() == "true"
        self._stt_model = os.getenv("SARVAM_STT_MODEL", "saaras:v3")
        self._tts_model = os.getenv("SARVAM_TTS_MODEL", "bulbul:v3")

        if self.api_key:
            logger.info("SarvamClient: API key found")
        else:
            logger.info("SarvamClient: SARVAM_API_KEY not set; Sarvam disabled")

    def is_available(self) -> bool:
        """True only when the master flag and API key are both present."""
        master = os.getenv("SARVAM_ENABLED", "false").lower() == "true"
        return bool(self.api_key) and master

    def stt_available(self) -> bool:
        return self.is_available() and self._stt_enabled

    def tts_available(self) -> bool:
        return self.is_available() and self._tts_enabled

    def _headers(self) -> dict:
        return {"api-subscription-key": self.api_key}

    def _to_sarvam_lang(self, lang: Optional[str]) -> Optional[str]:
        if not lang:
            return None
        return SARVAM_LANG.get(lang, lang)

    def _failure(self) -> dict:
        return {"text": "", "confidence": 0.0, "provider": "sarvam"}

    def _get_audio_duration_seconds(self, audio_path: str) -> Optional[float]:
        """Return duration if it can be detected; otherwise return None."""
        suffix = Path(audio_path).suffix.lower()

        if suffix == ".wav":
            try:
                with contextlib.closing(wave.open(audio_path, "rb")) as wav_file:
                    frames = wav_file.getnframes()
                    rate = wav_file.getframerate()
                    return frames / float(rate) if rate else None
            except Exception as exc:
                logger.warning("SarvamSTT: WAV duration check failed: %s", exc)

        try:
            from mutagen import File as MutagenFile

            audio = MutagenFile(audio_path)
            if audio and audio.info and getattr(audio.info, "length", None):
                return float(audio.info.length)
        except ImportError:
            logger.warning("SarvamSTT: cannot verify duration - proceeding anyway")
            return None
        except Exception as exc:
            logger.warning("SarvamSTT: duration check failed: %s", exc)
            return None

        logger.warning("SarvamSTT: cannot verify duration - proceeding anyway")
        return None

    async def transcribe(
        self,
        audio_path: str,
        language: Optional[str] = None,
    ) -> dict:
        """
        Call Sarvam /speech-to-text and return CraftConnect-normalized output.

        On failure:
            {"text": "", "confidence": 0.0, "provider": "sarvam"}
        """
        if not self.stt_available():
            return self._failure()

        if not os.path.exists(audio_path):
            logger.error("SarvamSTT: audio file not found: %s", audio_path)
            return self._failure()

        duration = self._get_audio_duration_seconds(audio_path)
        if duration is not None and duration > MAX_AUDIO_SECONDS:
            logger.warning(
                "SarvamSTT: audio duration %.2fs exceeds limit %ss; skipping Sarvam",
                duration,
                MAX_AUDIO_SECONDS,
            )
            return self._failure()

        lang_code = self._to_sarvam_lang(language)

        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
                with open(audio_path, "rb") as audio_file:
                    audio_bytes = audio_file.read()

                filename = Path(audio_path).name
                files = {"file": (filename, audio_bytes)}
                data: dict = {"model": self._stt_model, "mode": "transcribe"}
                if lang_code:
                    data["language_code"] = lang_code

                logger.info(
                    "SarvamSTT: POST %s model=%s lang=%s",
                    SARVAM_STT_URL,
                    self._stt_model,
                    lang_code,
                )
                resp = await client.post(
                    SARVAM_STT_URL,
                    headers=self._headers(),
                    files=files,
                    data=data,
                )

            if resp.status_code == 429:
                logger.warning("SarvamSTT: rate-limited (429)")
                return self._failure()
            if resp.status_code == 403:
                logger.error("SarvamSTT: forbidden (403); check API key")
                return self._failure()
            if resp.status_code != 200:
                logger.error("SarvamSTT: unexpected status %s", resp.status_code)
                return self._failure()

            body = resp.json()
            transcript = body.get("transcript", "").strip()
            raw_lang = body.get("language_code") or lang_code or ""
            lang_prob = body.get("language_probability")
            request_id = body.get("request_id", "")

            confidence = lang_prob if lang_prob is not None else 0.85
            reverse = {value: key for key, value in SARVAM_LANG.items() if len(key) == 2}
            short_lang = reverse.get(raw_lang, raw_lang.split("-")[0].lower())

            logger.info(
                "SarvamSTT: OK request_id=%s lang=%s confidence=%.2f text_len=%s",
                request_id,
                raw_lang,
                confidence,
                len(transcript),
            )
            return {
                "text": transcript,
                "confidence": round(confidence, 3),
                "language": short_lang,
                "provider": "sarvam",
                "request_id": request_id,
                "raw_language_code": raw_lang,
            }

        except httpx.TimeoutException:
            logger.warning("SarvamSTT: timeout after %ss", TIMEOUT_SECONDS)
            return self._failure()
        except Exception as exc:
            logger.error("SarvamSTT: unexpected error: %s", exc)
            return self._failure()

    async def text_to_speech(
        self,
        text: str,
        output_path: Path,
        language: Optional[str] = None,
        speaker: str = "shubh",
    ) -> bool:
        """Call Sarvam /text-to-speech, force WAV output, and write it to disk."""
        if not self.tts_available():
            return False

        if not text or not text.strip():
            return False

        if len(text) > 2500:
            logger.warning("SarvamTTS: text exceeds 2500 chars; truncating")
            text = text[:2500]

        lang_code = self._to_sarvam_lang(language) or "en-IN"
        payload = {
            "text": text,
            "target_language_code": lang_code,
            "model": self._tts_model,
            "speaker": speaker,
            "speech_sample_rate": 22050,
            "output_audio_codec": "wav",
        }

        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
                logger.info(
                    "SarvamTTS: POST %s lang=%s speaker=%s",
                    SARVAM_TTS_URL,
                    lang_code,
                    speaker,
                )
                resp = await client.post(
                    SARVAM_TTS_URL,
                    headers={**self._headers(), "Content-Type": "application/json"},
                    json=payload,
                )

            if resp.status_code == 429:
                logger.warning("SarvamTTS: rate-limited (429)")
                return False
            if resp.status_code == 403:
                logger.error("SarvamTTS: forbidden (403); check API key")
                return False
            if resp.status_code != 200:
                logger.error("SarvamTTS: unexpected status %s", resp.status_code)
                return False

            body = resp.json()
            audios = body.get("audios", [])
            if not audios:
                logger.error("SarvamTTS: response contained no audio data")
                return False

            audio_bytes = base64.b64decode(audios[0])
            if not audio_bytes:
                logger.error("SarvamTTS: decoded audio is empty")
                return False

            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(audio_bytes)
            logger.info(
                "SarvamTTS: wrote %s bytes to %s request_id=%s",
                len(audio_bytes),
                output_path,
                body.get("request_id", ""),
            )
            return True

        except httpx.TimeoutException:
            logger.warning("SarvamTTS: timeout after %ss", TIMEOUT_SECONDS)
            return False
        except Exception as exc:
            logger.error("SarvamTTS: unexpected error: %s", exc)
            return False

    async def translate(
        self,
        text: str,
        source_language: str,
        target_language: str = "en",
    ) -> dict:
        """Sarvam /translate placeholder; reserved for Phase 2 integration."""
        return {"text": "", "provider": "sarvam", "status": "not_implemented"}
