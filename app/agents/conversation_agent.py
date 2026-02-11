"""
Conversation Agent - Phase 2
Handles translation and refinement of messages between Artisans and Customers.
"""

import logging
import json
import asyncio
import os
from pathlib import Path
from typing import Dict, Any, Optional

from app.agents.base_agent import BaseAgent
from app.llm_backends.llm_router import LLMRouter
from app.services.stt_service import STTService

logger = logging.getLogger(__name__)

# TTS Voices
VOICE_MAP = {
  "en": "en-GB-SoniaNeural",
  "hi": "hi-IN-SwaraNeural",
  "kn": "kn-IN-GaganNeural"
}

# LOCKED PROMPTS (Best reconstruction based on requirements if originals missing)
INCOMING_TRANSLATION_PROMPT = """TASK: Translate this incoming customer message from English to {target_language}.
CONTEXT: An artisan is receiving a query about their craft on the CraftConnect marketplace.
REQUIREMENTS:
1. Translate the meaning accurately.
2. Use cultural nuances appropriate for {target_language} speakers.
3. If the message is rude/spam, flag it in the metadata (do not translate rudesse directly if offensive).
4. Output JSON only.

MESSAGE: "{text}"

OUTPUT FORMAT:
{{
    "translated_text": "...",
    "detected_intent": "inquiry|complaint|praise|spam",
    "tone": "neutral|positive|negative"
}}
"""

OUTGOING_REPLY_PROMPT = """TASK: Translate and refine this artisan's reply from {source_language} to Professional English.
CONTEXT: An artisan is replying to a customer on CraftConnect.
REQUIREMENTS:
1. Translate the core meaning accurately.
2. Refine the tone to be "Commerce-Safe" (Polite, Confident, Professional).
3. Fix grammar and clarity.
4. Ensure it sounds natural for a premium marketplace.
5. Output JSON only.

MESSAGE: "{text}"

OUTPUT FORMAT:
{{
    "final_english_text": "...",
    "original_tone": "...",
    "refinement_notes": "..."
}}
"""

class ConversationAgent(BaseAgent):
    AGENT_NAME = "ConversationAgent"
    AGENT_VERSION = "v1.0"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.llm_router = LLMRouter()
        self.stt_service = STTService()
        logger.info(f"{self.AGENT_NAME} initialized")

    def get_agent_name(self) -> str:
        return self.AGENT_NAME

    def get_agent_version(self) -> str:
        return self.AGENT_VERSION

    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute conversation task.
        
        Inputs:
            mode (str): "understand" | "reply"
            text (str): Message text (Optional if audio_path provided)
            audio_path (str): Path to audio file for STT (Optional)
            target_language (str): for "understand" (e.g., "Hindi", "Kannada")
            source_language (str): for "reply" (e.g., "Hindi", "Kannada")
            mission_id (str): Optional, for saving audio artifacts
            
        Returns:
            Dict with translated content and metadata
        """
        mode = inputs.get("mode")
        text = inputs.get("text")
        audio_path = inputs.get("audio_path")
        mission_id = inputs.get("mission_id") or "temp"
        source_language = inputs.get("source_language")
        
        
        # STT Handling
        if audio_path and not text:
            # Determine input language code
            lang_code = None
            if source_language:
                if "hindi" in source_language.lower(): lang_code = "hi"
                elif "kannada" in source_language.lower(): lang_code = "kn"
            
            stt_result = self.stt_service.transcribe(audio_path, language=lang_code)
            
            if stt_result and stt_result.get('text'):
                text = stt_result['text']
                # Store confidence for potential use
                confidence = stt_result.get('confidence', 0.0)
            else:
                # If STT fails, we can't proceed
                return {
                    "status": "ERROR",
                    "error": "STT Transcription failed"
                }

        if not text:
            raise ValueError("Input 'text' or 'audio_path' is required")
            
        if mode == "understand":
            target_lang = inputs.get("target_language", "Hindi")
            # 1. Translate
            result = self._handle_understand(text, target_lang)
            
            # 2. TTS (Optional but recommended for accessibility)
            translated_text = result.get("translated_text", "")
            if translated_text:
                audio_path = await self._generate_tts(translated_text, target_lang, mission_id)
                if audio_path:
                    result["audio_url"] = f"/data/missions/{mission_id}/audio/{os.path.basename(audio_path)}"
                    
            return result
            
            return result
            
        elif mode == "reply":
            source_lang = inputs.get("source_language", "Hindi")
            return self._handle_reply(text, source_lang)

        elif mode == "transcribe":
            # Just return the transcribed text (already processed by STT block above)
            return {
                "mode": "transcribe",
                "original_text": text
            }
            
        else:
            raise ValueError(f"Invalid mode: {mode}")

    def _handle_understand(self, text: str, target_lang: str) -> Dict[str, Any]:
        """Handle incoming customer message (En -> Native)"""
        prompt = INCOMING_TRANSLATION_PROMPT.format(
            target_language=target_lang,
            text=text
        )
        
        response, _, _ = self.llm_router.generate_with_fallback(
            prompt=prompt,
            max_tokens=400,
            temperature=0.2
        )
        
        result = self._parse_llm_json(response)
        
        return {
            "mode": "understand",
            "original_text": text,
            "target_language": target_lang,
            "translated_text": result.get("translated_text", ""),
            "metadata": {
                "intent": result.get("detected_intent"),
                "tone": result.get("tone")
            }
        }

    def _handle_reply(self, text: str, source_lang: str) -> Dict[str, Any]:
        """Handle outgoing artisan reply (Native -> Pro English)"""
        prompt = OUTGOING_REPLY_PROMPT.format(
            source_language=source_lang,
            text=text
        )
        
        response, _, _ = self.llm_router.generate_with_fallback(
            prompt=prompt,
            max_tokens=400,
            temperature=0.2
        )
        
        result = self._parse_llm_json(response)
        
        return {
            "mode": "reply",
            "original_text": text,
            "source_language": source_lang,
            "final_english_text": result.get("final_english_text", ""),
            "metadata": {
                "original_tone": result.get("original_tone"),
                "notes": result.get("refinement_notes")
            }
        }

    async def _generate_tts(self, text: str, lang_name: str, mission_id: str) -> Optional[str]:
        """Generate audio using Edge TTS with Retry Logic"""
        # Map lang name to code (simple heuristic or dict)
        lang_code = "en"
        if "hindi" in lang_name.lower(): lang_code = "hi"
        elif "kannada" in lang_name.lower(): lang_code = "kn"
        
        voice = VOICE_MAP.get(lang_code, VOICE_MAP["hi"]) # Default to Hindi if unknown non-English
        
        # Setup path
        data_dir = os.getenv("CRAFTCONNECT_DATA_DIR", "data")
        output_dir = Path(f"{data_dir}/missions/{mission_id}/audio")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"tts_{hash(text) % 10000}.mp3"
        output_path = output_dir / filename
        
        if output_path.exists():
            return str(output_path)

        # Retry logic for TTS generation
        for attempt in range(3):
            try:
                import edge_tts
                communicate = edge_tts.Communicate(text, voice)
                await communicate.save(str(output_path))
                
                # Check if file was actually created and has size
                if output_path.exists() and output_path.stat().st_size > 0:
                    return str(output_path)
                else:
                     logger.warning(f"TTS Attempt {attempt+1}: File created but empty.")
                     
            except Exception as e:
                logger.warning(f"TTS Generation failed (Attempt {attempt+1}/3): {e}")
                if attempt < 2:
                    await asyncio.sleep(0.5) # Short backoff

        # Fallback to gTTS if edge-tts fails completely
        try:
            logger.info("Falling back to gTTS...")
            from gtts import gTTS
            # gTTS language codes may differ slightly but en/hi/kn are standard
            tts = gTTS(text=text, lang=lang_code)
            tts.save(str(output_path))
            
            if output_path.exists() and output_path.stat().st_size > 0:
                logger.info("gTTS fallback successful")
                return str(output_path)
        except Exception as e_fallback:
             logger.error(f"gTTS Fallback failed: {e_fallback}")

        logger.error(f"TTS Generation completely failed for text: {text[:20]}...")
        return None

    def _parse_llm_json(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Helper to parse JSON from LLM response"""
        text = response.get("text", "{}")
        try:
            # Clean markdown code blocks if present
            text = text.replace("```json", "").replace("```", "").strip()
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse LLM JSON: {text[:100]}...")
            # Fallback for plain text response
            return {"translated_text": text, "final_english_text": text}
