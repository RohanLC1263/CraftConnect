
import logging
import os
import asyncio
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

class TTSService:
    """
    Service for Text-To-Speech generation.
    Supports edge-tts (Neural) and pyttsx3 (Offline fallback).
    """
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        
    async def generate_audio(self, text: str, output_path: Path, language: str = "en") -> Optional[Path]:
        """
        Generate audio from text.
        
        Args:
            text: Text to speak
            output_path: Path to save the audio file
            language: Language code (default: en)
            
        Returns:
            Path to the generated audio file or None if failed.
        """
        if not text:
            return None
            
        # Ensure directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Clean text
        clean_text = self._clean_text(text)
        
        # Try edge-tts first
        try:
            await self._generate_edge_tts(clean_text, output_path)
            logger.info(f"Generated Neural TTS audio at: {output_path}")
            return output_path
        except Exception as e:
            logger.warning(f"edge-tts failed: {e}")
            
        # Fallback to pyttsx3
        try:
            await self._generate_offline_tts(clean_text, output_path)
            logger.info(f"Generated Offline TTS audio at: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"TTS generation failed (Edge+Local): {e}")
            return None

    def _clean_text(self, text: str) -> str:
        """Remove markdown and citations for speech."""
        # Remove citation markers [CIT-001] and [PIC-001]
        text = re.sub(r'\[.*?\]', '', text) 
        # Remove headers
        text = re.sub(r'#+\s', '', text)
        # Remove bold markers
        text = re.sub(r'\*\*', '', text)
        return text.strip()

    async def _generate_edge_tts(self, text: str, output_path: Path):
        """Generate using edge-tts."""
        import edge_tts
        
        # Use British English Neural Voice for heritage feel
        VOICE = "en-GB-SoniaNeural"
        
        communicate = edge_tts.Communicate(text, VOICE)
        await communicate.save(str(output_path))

    async def _generate_offline_tts(self, text: str, output_path: Path):
        """Generate using pyttsx3 (runs in thread)."""
        import pyttsx3
        
        def _run_pyttsx3():
            engine = pyttsx3.init()
            engine.save_to_file(text, str(output_path))
            engine.runAndWait()
            
        await asyncio.to_thread(_run_pyttsx3)
