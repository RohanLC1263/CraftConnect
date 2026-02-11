"""
Explanation API Router - Read-only explanation endpoints

Provides:
- POST /api/explain/text - Explain content in native language
- POST /api/explain/safety - Safety check for messages
- POST /api/explain/tts - Text-to-speech for explanations
"""

import os
import uuid
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.agents.explanation_agent import ExplanationAgent
from app.llm_backends.llm_router import LLMRouter

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/explain", tags=["explanation"])


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class ExplainRequest(BaseModel):
    text: str
    target_language: str = "Hindi"  # Hindi or Kannada

class SafetyCheckRequest(BaseModel):
    text: str
    target_language: str = "Hindi"

class TTSRequest(BaseModel):
    text: str
    language: str = "en"  # en, hi, or kn

class ExplainResponse(BaseModel):
    explanation: str
    source_text: str
    target_language: str
    success: bool

class SafetyResponse(BaseModel):
    analysis: str
    source_text: str
    target_language: str
    success: bool

class TTSResponse(BaseModel):
    audio_url: str
    success: bool


# ============================================================================
# TTS VOICE MAPPING
# ============================================================================

VOICE_MAP = {
    "en": "en-GB-SoniaNeural",
    "hi": "hi-IN-SwaraNeural",
    "kn": "kn-IN-GaganNeural"
}


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.post("/text", response_model=ExplainResponse)
async def explain_text(request: ExplainRequest):
    """
    Explain English text in artisan's preferred language.
    READ-ONLY: Does not modify the source text.
    """
    try:
        agent = ExplanationAgent()
        result = await agent.execute({
            "action": "explain",
            "text": request.text,
            "target_language": request.target_language
        })
        
        if result.get("error"):
            raise HTTPException(status_code=400, detail=result["error"])
        
        return ExplainResponse(
            explanation=result.get("explanation", ""),
            source_text=result.get("source_text", request.text),
            target_language=request.target_language,
            success=result.get("success", False)
        )
    except Exception as e:
        logger.error(f"Explain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/safety", response_model=SafetyResponse)
async def safety_check(request: SafetyCheckRequest):
    """
    Analyze message for tone, promises, and risks.
    READ-ONLY: Does not modify the source text.
    """
    try:
        agent = ExplanationAgent()
        result = await agent.execute({
            "action": "safety_check",
            "text": request.text,
            "target_language": request.target_language
        })
        
        if result.get("error"):
            raise HTTPException(status_code=400, detail=result["error"])
        
        return SafetyResponse(
            analysis=result.get("analysis", ""),
            source_text=result.get("source_text", request.text),
            target_language=request.target_language,
            success=result.get("success", False)
        )
    except Exception as e:
        logger.error(f"Safety check error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tts", response_model=TTSResponse)
async def text_to_speech(request: TTSRequest):
    """
    Convert text to audio in specified language.
    Uses edge-tts for TTS generation.
    """
    try:
        import edge_tts
        
        voice = VOICE_MAP.get(request.language, VOICE_MAP["en"])
        
        # Generate unique filename
        filename = f"explanation_{uuid.uuid4().hex[:8]}.mp3"
        output_dir = os.path.join("artifacts", "audio")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, filename)
        
        # Generate audio
        communicate = edge_tts.Communicate(request.text, voice)
        await communicate.save(output_path)
        
        return TTSResponse(
            audio_url=f"/artifacts/audio/{filename}",
            success=True
        )
    except ImportError:
        logger.error("edge-tts not installed")
        raise HTTPException(status_code=500, detail="TTS service unavailable")
    except Exception as e:
        logger.error(f"TTS error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
