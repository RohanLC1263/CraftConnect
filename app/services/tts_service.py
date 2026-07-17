"""TTS Service - Text-to-Speech with optional Sarvam fallback chain."""

import asyncio
import logging
import re
import shutil
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

SARVAM_PREFERRED_LANGS = {"hi", "kn", "en"}
SARVAM_SPEAKERS: dict[str, str] = {
    "hi": "shubh",
    "kn": "shubh",
    "en": "shubh",
}


class TTSService:
    """
    Text-to-speech service.

    Chain for hi/kn/en: Sarvam Bulbul v3 -> Edge TTS -> pyttsx3
    Chain for others: Edge TTS -> pyttsx3
    """

    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self._sarvam: Optional[object] = None
        self._init_sarvam()

    def _init_sarvam(self):
        """Initialize SarvamClient without making a network call."""
        try:
            from app.services.sarvam_client import SarvamClient

            client = SarvamClient()
            if client.tts_available():
                self._sarvam = client
                logger.info("TTS: Sarvam client ready")
            else:
                logger.info("TTS: Sarvam TTS disabled or key missing")
        except ImportError:
            logger.warning("TTS: sarvam_client module not found")
        except Exception as exc:
            logger.warning("TTS: Sarvam init error: %s", exc)

    async def generate_audio(
        self,
        text: str,
        output_path: Path,
        language: str = "en",
    ) -> Optional[Path]:
        """Generate audio and return the output path, or None on failure."""
        if not text:
            return None

        output_path.parent.mkdir(parents=True, exist_ok=True)
        clean_text = self._clean_text(text)

        if language in SARVAM_PREFERRED_LANGS and self._sarvam:
            speaker = SARVAM_SPEAKERS.get(language, "shubh")
            sarvam_output = output_path
            temp_wav_path = None
            if output_path.suffix.lower() != ".wav":
                temp_wav_path = output_path.with_suffix(".sarvam.tmp.wav")
                sarvam_output = temp_wav_path

            logger.info(
                "TTS: Trying Sarvam Bulbul v3 (lang=%s, speaker=%s)",
                language,
                speaker,
            )
            success = await self._sarvam.text_to_speech(
                text=clean_text,
                output_path=sarvam_output,
                language=language,
                speaker=speaker,
            )
            if success and sarvam_output.exists() and sarvam_output.stat().st_size > 0:
                if temp_wav_path:
                    shutil.copyfile(temp_wav_path, output_path)
                    temp_wav_path.unlink(missing_ok=True)
                logger.info("TTS: Sarvam success -> %s", output_path)
                return output_path
            if temp_wav_path and temp_wav_path.exists():
                temp_wav_path.unlink(missing_ok=True)
            logger.warning("TTS: Sarvam failed; falling back to Edge TTS")

        try:
            await self._generate_edge_tts(clean_text, output_path)
            logger.info("TTS: Edge TTS success -> %s", output_path)
            return output_path
        except Exception as exc:
            logger.warning("TTS: Edge TTS failed: %s", exc)

        try:
            await self._generate_offline_tts(clean_text, output_path)
            logger.info("TTS: pyttsx3 success -> %s", output_path)
            return output_path
        except Exception as exc:
            logger.error("TTS: All backends failed: %s", exc)
            return None

    def _clean_text(self, text: str) -> str:
        """Remove markdown and citation markers for speech."""
        text = re.sub(r"\[.*?\]", "", text)
        text = re.sub(r"#+\s", "", text)
        text = re.sub(r"\*\*", "", text)
        return text.strip()

    async def _generate_edge_tts(self, text: str, output_path: Path):
        """Generate using Edge TTS."""
        import edge_tts

        voice = "en-GB-SoniaNeural"
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))

    async def _generate_offline_tts(self, text: str, output_path: Path):
        """Generate using pyttsx3 in a thread."""
        import pyttsx3

        def _run():
            engine = pyttsx3.init()
            engine.save_to_file(text, str(output_path))
            engine.runAndWait()

        await asyncio.to_thread(_run)
