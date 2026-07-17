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
INCOMING_TRANSLATION_PROMPT = """You are a marketplace translation engine.
Translate the customer message from English to {target_language}.

Rules:
- Return exactly one JSON object and nothing else.
- Do not add explanations, bullet points, markdown fences, labels, or notes.
- Keep the translation natural, concise, and faithful to the original meaning.
- detected_intent must be one of: inquiry, complaint, praise, spam.
- tone must be one of: neutral, positive, negative.
- If the message is rude or spammy, keep translated_text brief and safe for an artisan to read.

Message: {text_json}

Return this exact JSON shape:
{{
  "translated_text": "...",
  "detected_intent": "inquiry|complaint|praise|spam",
  "tone": "neutral|positive|negative"
}}
"""

OUTGOING_REPLY_PROMPT = """You are a marketplace translation engine.
Translate the artisan's reply from {source_language} to polished professional English.

Rules:
- Return exactly one JSON object and nothing else.
- Do not add explanations, bullet points, markdown fences, labels, or notes outside the JSON.
- Keep the meaning faithful to the original.
- Make the English clear, polite, and concise.
- original_tone should be a short label like neutral, warm, apologetic, confident, or urgent.
- refinement_notes should be short and practical, not an essay.

Message: {text_json}

Return this exact JSON shape:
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
            
            stt_result = await self.stt_service.transcribe(audio_path, language=lang_code)
            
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
            result = await self._handle_understand(text, target_lang)
            
            # 2. TTS (Optional but recommended for accessibility)
            translated_text = result.get("translated_text", "")
            if translated_text:
                audio_path = await self._generate_tts(translated_text, target_lang, mission_id)
                if audio_path:
                    result["audio_url"] = f"/data/missions/{mission_id}/audio/{os.path.basename(audio_path)}"
                    
            return result
            
        elif mode == "reply":
            source_lang = inputs.get("source_language", "Hindi")
            return await self._handle_reply(text, source_lang)

        elif mode == "transcribe":
            # Just return the transcribed text (already processed by STT block above)
            return {
                "mode": "transcribe",
                "original_text": text
            }
            
        else:
            raise ValueError(f"Invalid mode: {mode}")

    async def _handle_understand(self, text: str, target_lang: str) -> Dict[str, Any]:
        """Handle incoming customer message (En -> Native)"""
        prompt = INCOMING_TRANSLATION_PROMPT.format(
            target_language=target_lang,
            text_json=json.dumps(text, ensure_ascii=False)
        )
        
        response, _, _ = await self.llm_router.generate_for_translation(
            prompt=prompt,
            max_tokens=180,
            temperature=0.0
        )
        
        result = self._parse_llm_json(response, mode="understand")
        
        # Retry once if translation text is empty or raw unparsed text
        if not result.get("translated_text") or result.get("translated_text") == response.get("text", "").strip():
            logger.warning("ConversationAgent: JSON parse failed on first attempt, retrying...")
            response, _, _ = await self.llm_router.generate_for_translation(
                prompt=prompt,
                max_tokens=180,
                temperature=0.1
            )
            result = self._parse_llm_json(response, mode="understand")
        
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

    async def _handle_reply(self, text: str, source_lang: str) -> Dict[str, Any]:
        """Handle outgoing artisan reply (Native -> Pro English)"""
        prompt = OUTGOING_REPLY_PROMPT.format(
            source_language=source_lang,
            text_json=json.dumps(text, ensure_ascii=False)
        )
        
        response, _, _ = await self.llm_router.generate_for_translation(
            prompt=prompt,
            max_tokens=180,
            temperature=0.0
        )
        
        result = self._parse_llm_json(response, mode="reply")
        
        # Retry once if translation text is empty or raw unparsed text
        if not result.get("final_english_text") or result.get("final_english_text") == response.get("text", "").strip():
            logger.warning("ConversationAgent: JSON parse failed on first attempt, retrying...")
            response, _, _ = await self.llm_router.generate_for_translation(
                prompt=prompt,
                max_tokens=180,
                temperature=0.1
            )
            result = self._parse_llm_json(response, mode="reply")
        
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

    # TODO: integrate SarvamClient.text_to_speech() here for hi/kn (Sarvam TTS phase 2)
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
        
        filename = f"tts_{hash(text) % 100000}_{mission_id[:8]}.mp3"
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

    def _extract_first_json_object(self, text: str) -> Optional[str]:
        """Extract the first balanced JSON object from noisy LLM output."""
        start = text.find("{")
        if start == -1:
            return None

        depth = 0
        in_string = False
        escape = False

        for idx in range(start, len(text)):
            ch = text[idx]

            if escape:
                escape = False
                continue

            if ch == "\\" and in_string:
                escape = True
                continue

            if ch == '"':
                in_string = not in_string
                continue

            if in_string:
                continue

            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start:idx + 1]

        return None

    def _parse_llm_json(self, response: Dict[str, Any], mode: str) -> Dict[str, Any]:
        """Parse the structured portion of the LLM response and normalize keys."""
        text = response.get("text", "{}")
        text = text.replace("```json", "").replace("```", "").strip()

        candidates = [text]
        extracted = self._extract_first_json_object(text)
        if extracted and extracted != text:
            candidates.insert(0, extracted)

        parsed: Dict[str, Any] = {}
        for candidate in candidates:
            try:
                parsed = json.loads(candidate)
                break
            except json.JSONDecodeError:
                continue

        if parsed:
            if mode == "understand":
                return {
                    "translated_text": str(parsed.get("translated_text", "")).strip(),
                    "detected_intent": str(parsed.get("detected_intent", "inquiry")).strip().lower() or "inquiry",
                    "tone": str(parsed.get("tone", "neutral")).strip().lower() or "neutral",
                }
            return {
                "final_english_text": str(parsed.get("final_english_text", "")).strip(),
                "original_tone": str(parsed.get("original_tone", "neutral")).strip() or "neutral",
                "refinement_notes": str(parsed.get("refinement_notes", "")).strip(),
            }

        logger.warning(f"Failed to parse LLM JSON: {text[:200]}...")
        if mode == "understand":
            return {
                "translated_text": text,
                "detected_intent": "inquiry",
                "tone": "neutral",
            }
        return {
            "final_english_text": text,
            "original_tone": "neutral",
            "refinement_notes": "",
        }
