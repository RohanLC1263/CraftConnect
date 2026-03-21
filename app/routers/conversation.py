from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
from app.core.auth import get_current_user, AuthenticatedUser
from app.core.ratelimit import limiter
from app.agents.conversation_agent import ConversationAgent
import shutil
import os
import uuid
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/conversation", tags=["conversation"])

# Global Agent Instance (Stateless)
conversation_agent = ConversationAgent()

ALLOWED_AUDIO_EXTENSIONS = {".webm", ".wav", ".mp3", ".m4a", ".ogg"}


# Requests Models
class UnderstandRequest(BaseModel):
    text: str
    target_language: str = "Hindi"
    mission_id: Optional[str] = None


class ReplyRequest(BaseModel):
    text: str
    source_language: str = "Hindi"
    mission_id: Optional[str] = None


def _safe_audio_extension(filename: str) -> str:
    ext = Path(filename or "").suffix.lower()
    return ext if ext in ALLOWED_AUDIO_EXTENSIONS else ".webm"


def _build_temp_audio_path(prefix: str, user_id: str, original_filename: str) -> Path:
    temp_dir = Path("data/temp_audio")
    temp_dir.mkdir(parents=True, exist_ok=True)
    ext = _safe_audio_extension(os.path.basename(original_filename))
    return temp_dir / f"{prefix}{user_id}_{uuid.uuid4().hex}{ext}"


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
    except Exception:
        logger.exception("Understand endpoint failed")
        raise HTTPException(status_code=500, detail="Failed to process translation request")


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
    except Exception:
        logger.exception("Reply endpoint failed")
        raise HTTPException(status_code=500, detail="Failed to process reply request")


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
        temp_path = _build_temp_audio_path("", user.user_id, audio.filename or "upload.webm")

        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)

        inputs = {
            "mode": "reply",
            "audio_path": str(temp_path),
            "text": None,  # Will be filled by STT
            "source_language": source_language,
            "mission_id": mission_id
        }

        result = await conversation_agent.execute(inputs)
        return result

    except Exception:
        logger.exception("Audio reply endpoint failed")
        raise HTTPException(status_code=500, detail="Failed to process audio reply")
    finally:
        if temp_path and temp_path.exists():
            try:
                os.remove(temp_path)
            except OSError:
                logger.warning("Failed to cleanup temp audio file: %s", temp_path)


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
        temp_path = _build_temp_audio_path("transcribe_", user.user_id, audio.filename or "upload.webm")

        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)

        inputs = {
            "mode": "transcribe",
            "audio_path": str(temp_path),
            "text": None,  # Will be filled by STT
            "source_language": source_language,
            "mission_id": mission_id
        }

        result = await conversation_agent.execute(inputs)
        return result

    except Exception:
        logger.exception("Transcribe endpoint failed")
        raise HTTPException(status_code=500, detail="Failed to transcribe audio")
    finally:
        if temp_path and temp_path.exists():
            try:
                os.remove(temp_path)
            except OSError:
                logger.warning("Failed to cleanup temp audio file: %s", temp_path)