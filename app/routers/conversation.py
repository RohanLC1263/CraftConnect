from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
from app.core.auth import get_current_user, AuthenticatedUser
from app.core.ratelimit import limiter
from app.agents.conversation_agent import ConversationAgent
import shutil
import os
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/conversation", tags=["conversation"])

# Global Agent Instance (Stateless)
conversation_agent = ConversationAgent()

# Requests Models
class UnderstandRequest(BaseModel):
    text: str
    target_language: str = "Hindi"
    mission_id: Optional[str] = None

class ReplyRequest(BaseModel):
    text: str
    source_language: str = "Hindi"
    mission_id: Optional[str] = None

@router.post("/understand")
@limiter.limit("10/minute")
async def understand_message(
    request: Request,
    body: UnderstandRequest,
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Translate customer message (English -> Native)
    """
    try:
        inputs = {
            "mode": "understand",
            "text": body.text,
            "target_language": body.target_language,
            "mission_id": body.mission_id
        }
        result = await conversation_agent.execute(inputs)
        return result
    except Exception as e:
        logger.error(f"Understand endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reply")
@limiter.limit("10/minute")
async def reply_message(
    request: Request,
    body: ReplyRequest,
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Refine artisan reply (Native -> English)
    """
    try:
        inputs = {
            "mode": "reply",
            "text": body.text,
            "source_language": body.source_language,
            "mission_id": body.mission_id
        }
        result = await conversation_agent.execute(inputs)
        return result
    except Exception as e:
        logger.error(f"Reply endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reply/audio")
@limiter.limit("5/minute")
async def reply_message_audio(
    request: Request,
    audio: UploadFile = File(...),
    source_language: str = Form("Hindi"),
    mission_id: str = Form("temp"),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Refine artisan reply from Audio (Voice -> English)
    """
    temp_path = None
    try:
        # Save temp audio
        temp_dir = Path("data/temp_audio")
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = temp_dir / f"{user.user_id}_{audio.filename}"
        
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)
            
        inputs = {
            "mode": "reply",
            "audio_path": str(temp_path),
            "text": None, # Will be filled by STT
            "source_language": source_language,
            "mission_id": mission_id
        }
        
        result = await conversation_agent.execute(inputs)
        return result
        
    except Exception as e:
        logger.error(f"Audio reply endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup
        if temp_path and temp_path.exists():
            try:
                os.remove(temp_path)
            except:
                pass


@router.post("/transcribe")
@limiter.limit("10/minute")
async def transcribe_audio(
    request: Request,
    audio: UploadFile = File(...),
    source_language: str = Form("Hindi"),
    mission_id: str = Form("temp"),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Transcribe audio only (Voice -> Native Text)
    Does NOT generate English reply immediately.
    """
    temp_path = None
    try:
        # Save temp audio
        temp_dir = Path("data/temp_audio")
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = temp_dir / f"transcribe_{user.user_id}_{audio.filename}"
        
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)
            
        inputs = {
            "mode": "transcribe",
            "audio_path": str(temp_path),
            "text": None, # Will be filled by STT
            "source_language": source_language,
            "mission_id": mission_id
        }
        
        result = await conversation_agent.execute(inputs)
        return result
        
    except Exception as e:
        logger.error(f"Transcribe endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup
        if temp_path and temp_path.exists():
            try:
                os.remove(temp_path)
            except:
                pass
