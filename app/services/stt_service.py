"""
STT Service - Speech-to-Text with provider fallback.

Fallback chain:
  Hindi / Kannada: Sarvam -> Groq -> local faster-whisper -> mock
  Other languages: Groq -> local faster-whisper -> mock
"""

import logging
import math
import os
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

SARVAM_PREFERRED_LANGS = {"hi", "kn"}


class STTService:
    """Speech-to-text service with Sarvam-first handling for Hindi/Kannada."""

    def __init__(self, prefer_cloud: bool = False):
        self.prefer_cloud = prefer_cloud
        self.groq_client = None
        self.local_model = None
        self._sarvam = None

        self._init_groq()
        self._init_sarvam()

    def _init_sarvam(self):
        """Initialize SarvamClient without making a network call."""
        try:
            from app.services.sarvam_client import SarvamClient

            client = SarvamClient()
            if client.stt_available():
                self._sarvam = client
                logger.info("STT: Sarvam client ready")
            else:
                logger.info("STT: Sarvam STT disabled or key missing")
        except ImportError:
            logger.warning("STT: sarvam_client module not found")
        except Exception as exc:
            logger.warning("STT: Sarvam init error: %s", exc)

    def _init_groq(self):
        """Initialize Groq client for optional cloud STT."""
        api_key = os.getenv("GROQ_API_KEY")
        if api_key:
            try:
                from groq import Groq

                self.groq_client = Groq(api_key=api_key)
                logger.info("STT: Groq client initialized")
            except ImportError:
                logger.warning("STT: groq package not installed")
        else:
            logger.info("STT: GROQ_API_KEY not set")

    def _ensure_local_model(self):
        if not self.local_model:
            self._init_local_whisper()

    def _init_local_whisper(self):
        """Initialize local faster-whisper model lazily."""
        try:
            from faster_whisper import WhisperModel

            model_size = os.getenv("WHISPER_MODEL_SIZE", "tiny")
            cache_dir = os.path.join(os.getcwd(), "data", "models", "whisper")
            os.makedirs(cache_dir, exist_ok=True)
            self.local_model = WhisperModel(
                model_size,
                device="cpu",
                compute_type="int8",
                download_root=cache_dir,
            )
            logger.info("STT: Local faster-whisper ready (model=%s)", model_size)
        except ImportError:
            logger.warning("STT: faster-whisper not installed")
        except Exception as exc:
            import traceback

            logger.error("STT: Failed to load local whisper: %s", exc)
            logger.error(traceback.format_exc())

    async def transcribe(
        self,
        audio_path: str,
        language: Optional[str] = None,
        use_cloud: bool = False,
    ) -> Dict[str, Any]:
        """
        Transcribe audio to text.

        Returns:
            {"text": str, "confidence": float}
        """
        logger.info(
            "STT: Starting transcription (audio=%s, language=%s, use_cloud=%s)",
            audio_path,
            language,
            use_cloud,
        )

        is_sarvam_preferred = language in SARVAM_PREFERRED_LANGS

        if is_sarvam_preferred and self._sarvam:
            logger.info("STT: Trying Sarvam")
            result = await self._sarvam.transcribe(audio_path, language=language)
            if result and result.get("text"):
                logger.info("STT: Sarvam success; text_len=%s", len(result["text"]))
                return {
                    "text": result["text"],
                    "confidence": result.get("confidence", 0.0),
                }
            logger.warning("STT: Sarvam failed or returned empty")

        if (is_sarvam_preferred or use_cloud or self.prefer_cloud) and self.groq_client:
            logger.info("STT: Trying Groq Whisper")
            result = self._transcribe_groq(audio_path, language)
            if result and result.get("text"):
                logger.info("STT: Groq success; text_len=%s", len(result["text"]))
                return result
            logger.warning("STT: Groq failed or returned empty")

        logger.info("STT: Trying local faster-whisper")
        self._ensure_local_model()
        if self.local_model:
            result = self._transcribe_local(audio_path, language)
            if result and result.get("text"):
                logger.info("STT: Local success; text_len=%s", len(result["text"]))
                return result
            logger.warning("STT: Local failed or returned empty")
        else:
            logger.error("STT: Local model failed to initialize")

        if self.groq_client and not (is_sarvam_preferred or use_cloud or self.prefer_cloud):
            logger.warning("STT: Local failed; falling back to Groq")
            result = self._transcribe_groq(audio_path, language)
            if result and result.get("text"):
                logger.info("STT: Groq fallback success; text_len=%s", len(result["text"]))
                return result
            logger.error("STT: Groq fallback also failed")

        if not self.local_model and not self.groq_client and not self._sarvam:
            logger.warning("STT: Using mock fallback")
            return {
                "text": "(Mock) This is a simulated answer for testing purposes.",
                "confidence": 0.95,
            }

        logger.error("STT: ALL BACKENDS FAILED")
        logger.error("  local=%s", self.local_model is not None)
        logger.error("  groq=%s", self.groq_client is not None)
        logger.error("  sarvam=%s", self._sarvam is not None)
        logger.error("  audio_exists=%s", os.path.exists(audio_path))
        return {"text": "", "confidence": 0.0}

    def _transcribe_local(self, audio_path: str, language: Optional[str] = None) -> dict:
        """Transcribe using local faster-whisper."""
        self._ensure_local_model()
        if not self.local_model:
            return {"text": "", "confidence": 0.0}

        try:
            segments, info = self.local_model.transcribe(
                audio_path,
                beam_size=5,
                language=language,
            )
            segment_list = list(segments)
            text = " ".join(segment.text for segment in segment_list)

            confidences = []
            for segment in segment_list:
                if hasattr(segment, "avg_logprob"):
                    conf = math.exp(segment.avg_logprob) if segment.avg_logprob > -5 else 0.1
                    confidences.append(min(conf, 1.0))
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

            logger.info(
                "STT: Local complete (lang=%s, confidence=%.2f)",
                info.language,
                avg_confidence,
            )
            return {"text": text.strip(), "confidence": round(avg_confidence, 3)}
        except Exception as exc:
            logger.error("STT: Local transcription failed: %s", exc)
            return {"text": "", "confidence": 0.0}

    def _estimate_groq_confidence(self, text: str) -> float:
        """Estimate transcript confidence from text quality."""
        if not text or not text.strip():
            return 0.0

        words = text.strip().split()
        word_count = len(words)
        if word_count < 2:
            return 0.25
        if word_count < 4:
            return 0.45

        alpha_words = [word for word in words if any(ch.isalpha() for ch in word)]
        alpha_ratio = len(alpha_words) / word_count if word_count else 0
        if alpha_ratio < 0.5:
            return 0.30

        base = 0.60
        length_bonus = min(0.20, word_count * 0.01)
        alpha_bonus = (alpha_ratio - 0.5) * 0.40
        return round(min(base + length_bonus + alpha_bonus, 0.92), 3)

    def _transcribe_groq(self, audio_path: str, language: Optional[str] = None) -> dict:
        """Transcribe using Groq Whisper API."""
        try:
            kwargs: dict = {
                "model": "whisper-large-v3",
                "response_format": "text",
            }
            if language:
                kwargs["language"] = language

            with open(audio_path, "rb") as audio_file:
                kwargs["file"] = (os.path.basename(audio_path), audio_file.read())
                transcription = self.groq_client.audio.transcriptions.create(**kwargs)

            text = transcription if isinstance(transcription, str) else str(transcription)
            confidence = self._estimate_groq_confidence(text)
            logger.info("STT: Groq transcription complete")
            return {"text": text, "confidence": confidence}
        except Exception as exc:
            logger.error("STT: Groq transcription failed: %s", exc)
            return {"text": "", "confidence": 0.0}

    def is_available(self) -> bool:
        return (
            self.local_model is not None
            or self.groq_client is not None
            or self._sarvam is not None
        )

    def get_backend_info(self) -> dict:
        sarvam_ok = self._sarvam is not None
        groq_ok = self.groq_client is not None
        local_ok = self.local_model is not None

        if sarvam_ok:
            default = "sarvam"
        elif groq_ok:
            default = "groq"
        elif local_ok:
            default = "local"
        else:
            default = "none"

        return {
            "sarvam_available": sarvam_ok,
            "groq_available": groq_ok,
            "local_available": local_ok,
            "default_indic": "sarvam" if sarvam_ok else ("groq" if groq_ok else "local"),
            "default_other": "groq" if groq_ok else ("local" if local_ok else "none"),
            "default": default,
            "cost": "FREE" if (not sarvam_ok and local_ok) else "MIXED",
        }
