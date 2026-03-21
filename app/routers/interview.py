"""
Interview API Router
Exposes CustomizationInterviewAgent functionality via REST endpoints.
"""
import os
import logging
import shutil
import re
from pathlib import Path
from typing import Optional, Dict, Any
from fastapi import APIRouter, File, UploadFile, HTTPException, Form, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.agents.customization_interview_agent import (
    CustomizationInterviewAgent,
    SessionNotFoundException,
    InvalidQuestionException,
    TranscriptionException,
    InsufficientAnswersException
)

logger = logging.getLogger(__name__)
DATA_DIR = Path(os.getenv("CRAFTCONNECT_DATA_DIR", "data"))
ANSWER_AUDIO_DIR = DATA_DIR / "audio" / "answers"

router = APIRouter(prefix="/api/interview", tags=["interview"])

# Initialize agent (singleton)
interview_agent = CustomizationInterviewAgent()


# ========================================
# Pydantic Response Models
# ========================================

class QuestionData(BaseModel):
    """Question data structure."""
    index: int
    id: str
    text_native: str
    text_english: str
    audio_url: str
    category: str


class InitializeResponse(BaseModel):
    """Response for session initialization."""
    session_id: str
    language: str
    total_questions: int
    current_question: QuestionData


class TranscriptionData(BaseModel):
    """Transcription result."""
    native: str
    confidence: float


class TranslationData(BaseModel):
    """Translation result."""
    english: str


class SubmitAnswerSuccessResponse(BaseModel):
    """Response for successful answer submission."""
    status: str
    transcription: TranscriptionData
    translation: TranslationData
    next_question: Optional[QuestionData]


class SubmitAnswerRetryResponse(BaseModel):
    """Response when retry is required."""
    status: str
    error: str
    message: str
    confidence: float
    transcription: str


class ProgressData(BaseModel):
    """Interview progress data."""
    current: int
    total: int
    answered: int


class CurrentQuestionResponse(BaseModel):
    """Response for get current question."""
    session_id: str
    status: str
    progress: ProgressData
    current_question: Optional[QuestionData]


class CompleteInterviewResponse(BaseModel):
    """Response for interview completion."""
    status: str
    session_id: str
    answers_count: int
    customization_data: Dict[str, Any]
    completed_at: str


class ErrorResponse(BaseModel):
    """Standardized error response."""
    error: str
    message: str
    details: Optional[str] = None


# ========================================
# Helper Functions
# ========================================

async def save_audio_file(
    session_id: str,
    question_id: str,
    audio: UploadFile
) -> str:
    """
    Saves uploaded audio file to disk.
    
    Args:
        session_id: Interview session ID
        question_id: Question being answered
        audio: Uploaded audio file
        
    Returns:
        File path where audio was saved
    """
    # Ensure directory exists in the writable data directory
    ANSWER_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    
    # Construct filename
    filename = f"{session_id}_{question_id}.webm"
    filepath = str(ANSWER_AUDIO_DIR / filename)
    
    # Write file
    try:
        with open(filepath, "wb") as f:
            shutil.copyfileobj(audio.file, f)
        
        # Check if file was saved correctly
        size = os.path.getsize(filepath)
        logger.info(f"Audio file saved: {filepath} ({size} bytes)")
        return filepath
    except Exception as e:
        logger.error(f"Failed to save audio file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save audio file: {str(e)}"
        )




def _safe_question_audio_filename(filename: str) -> str:
    cleaned = os.path.basename((filename or "").strip())
    if cleaned != filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "invalid_filename", "message": "Invalid audio filename"}
        )
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9_\-]*\.mp3$", cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "invalid_filename", "message": "Invalid audio filename"}
        )
    return cleaned
def handle_agent_exception(e: Exception) -> HTTPException:
    """
    Converts agent exceptions to HTTP exceptions with appropriate status codes.
    
    Args:
        e: Exception from agent
        
    Returns:
        HTTPException with appropriate status code and message
    """
    if isinstance(e, SessionNotFoundException):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "session_not_found", "message": str(e)}
        )
    elif isinstance(e, InvalidQuestionException):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "invalid_question", "message": str(e)}
        )
    elif isinstance(e, TranscriptionException):
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "transcription_failed", "message": str(e)}
        )
    elif isinstance(e, InsufficientAnswersException):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "insufficient_answers", "message": str(e)}
        )
    elif isinstance(e, ValueError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "validation_error", "message": str(e)}
        )
    else:
        logger.exception(f"Unexpected error in interview agent: {e}")
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "internal_error", "message": "An unexpected error occurred"}
        )


# ========================================
# API Endpoints
# ========================================

@router.post("/initialize", response_model=InitializeResponse, status_code=status.HTTP_201_CREATED)
async def initialize_interview(
    language: str = Form(..., description="Language code: 'hi' or 'kn'"),
    artisan_id: Optional[str] = Form(None, description="Optional artisan identifier")
):
    """
    Initialize a new interview session.
    
    Creates a new session in the database and returns the first question
    with audio URL.
    
    Args:
        language: Language code ('hi' for Hindi, 'kn' for Kannada)
        artisan_id: Optional artisan identifier for tracking
        
    Returns:
        Session data with first question
        
    Raises:
        400: Invalid language code
        500: Internal server error
    """
    logger.info(f"Initializing interview session: language={language}, artisan={artisan_id}")
    
    try:
        result = await interview_agent.initialize_session(
            language=language,
            artisan_id=artisan_id
        )
        
        logger.info(f"Session initialized: {result['session_id']}")
        return result
        
    except Exception as e:
        raise handle_agent_exception(e)


@router.post("/submit-answer")
async def submit_answer(
    session_id: str = Form(..., description="Interview session ID"),
    question_id: str = Form(..., description="Question being answered"),
    audio: UploadFile = File(..., description="Audio recording (WebM format)")
):
    """
    Submit answer to current question (BLOCKING).
    
    This endpoint is SYNCHRONOUS and BLOCKING. It will:
    1. Save audio file to disk
    2. Transcribe audio via STT
    3. Check confidence score
    4. Translate to English (if confidence >= 0.70)
    5. Save to database
    6. Return next question
    
    Expected processing time: 5-10 seconds
    
    Args:
        session_id: Interview session ID
        question_id: ID of question being answered
        audio: Audio file (WebM format from browser MediaRecorder)
        
    Returns:
        Success response with transcription, translation, and next question
        OR retry response if confidence < 0.70
        
    Raises:
        400: Invalid question (wrong order or session state)
        404: Session not found
        422: Invalid file format
        500: Transcription or internal error
    """
    logger.info(f"Processing answer: session={session_id}, question={question_id}")
    
    # Validate audio file
    if not audio.filename:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "invalid_file", "message": "Audio file is required"}
        )
    
    # Save audio file to disk
    try:
        audio_path = await save_audio_file(session_id, question_id, audio)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Failed to save audio file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "file_save_error", "message": str(e)}
        )
    
    # Process answer (BLOCKING - this is intentional)
    try:
        result = await interview_agent.process_answer(
            session_id=session_id,
            question_id=question_id,
            audio_file_path=audio_path
        )
        
        logger.info(f"Answer processed: status={result['status']}")
        return result
        
    except TranscriptionException as e:
        # Specific handling for transcription failures
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "transcription_failed", 
                "message": f"Speech recognition failed: {str(e)}. Please ensure your audio is clear and try again."
            }
        )
    except Exception as e:
        # If processing fails, optionally delete the audio file
        # (commented out to keep for debugging)
        # try:
        #     Path(audio_path).unlink(missing_ok=True)
        # except Exception:
        #     pass
        
        logger.exception(f"Unexpected error processing answer: {e}")
        raise handle_agent_exception(e)


@router.get("/current/{session_id}", response_model=CurrentQuestionResponse)
async def get_current_question(session_id: str):
    """
    Get current question for a session (resume capability).
    
    Useful when artisan closes browser and returns later, or when
    page is refreshed mid-interview.
    
    Args:
        session_id: Interview session ID
        
    Returns:
        Current question data with progress information
        
    Raises:
        404: Session not found
        500: Internal server error
    """
    logger.info(f"Getting current question: session={session_id}")
    
    try:
        result = await interview_agent.get_current_question(session_id)
        
        logger.info(f"Current question retrieved: progress={result['progress']}")
        return result
        
    except Exception as e:
        raise handle_agent_exception(e)


@router.post("/complete", response_model=CompleteInterviewResponse)
async def complete_interview(
    session_id: str = Form(..., description="Interview session ID")
):
    """
    Complete interview and retrieve customization data.
    
    Marks the session as completed and returns all answers formatted
    for use in listing generation.
    
    Requires at least 3 answers to be completed.
    
    Args:
        session_id: Interview session ID
        
    Returns:
        Completion status with customization data
        
    Raises:
        400: Insufficient answers (< 3)
        404: Session not found
        500: Internal server error
    """
    logger.info(f"Completing interview: session={session_id}")
    
    try:
        result = await interview_agent.complete_interview(session_id)
        
        logger.info(f"Interview completed: {result['answers_count']} answers")
        return result
        
    except Exception as e:
        raise handle_agent_exception(e)


@router.get("/audio/questions/{filename}")
async def serve_question_audio(filename: str):
    """
    Serve pre-generated question audio files.
    
    Audio files are pre-generated TTS in Hindi and Kannada for all
    5 interview questions.
    
    Args:
        filename: Audio filename (e.g., 'hi_subject_matter.mp3')
        
    Returns:
        Audio file with appropriate headers
        
    Raises:
        404: File not found
    """
    safe_filename = _safe_question_audio_filename(filename)
    file_path = Path("audio/questions") / safe_filename
    
    if not file_path.exists() or not file_path.is_file():
        logger.warning(f"Audio file not found: {filename}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "file_not_found", "message": f"Audio file not found: {filename}"}
        )
    
    # Serve file with caching headers
    return FileResponse(
        path=file_path,
        media_type="audio/mpeg",
        headers={
            "Cache-Control": "public, max-age=86400",  # Cache for 24 hours
            "Accept-Ranges": "bytes"
        }
    )


# ========================================
# Diagnostic Endpoints
# ========================================

@router.get("/stt-status")
async def get_stt_status():
    """
    Diagnostic endpoint for STT service status.
    
    Returns information about available STT backends and their configuration.
    Useful for debugging transcription issues.
    
    Returns:
        Backend availability and configuration info
    """
    backend_info = interview_agent.conversation_agent.stt_service.get_backend_info()
    
    # Add additional diagnostic info
    backend_info["prefer_cloud"] = interview_agent.conversation_agent.stt_service.prefer_cloud
    backend_info["confidence_threshold"] = interview_agent.confidence_threshold
    
    return backend_info


# ========================================
# Health Check Endpoint
# ========================================

@router.get("/health")
async def interview_health():
    """
    Health check for interview system.
    
    Verifies that:
    - Agent is initialized
    - Question audio directory exists
    - Answer audio directory exists
    
    Returns:
        Health status
    """
    health_status = {
        "status": "healthy",
        "agent_initialized": interview_agent is not None,
        "question_audio_dir_exists": Path("audio/questions").exists(),
        "answer_audio_dir_exists": ANSWER_AUDIO_DIR.exists(),
        "confidence_threshold": interview_agent.confidence_threshold,
        "total_questions": interview_agent.total_questions
    }
    
    # Check if any critical component is missing
    if not all([
        health_status["agent_initialized"],
        health_status["question_audio_dir_exists"]
    ]):
        health_status["status"] = "degraded"
    
    return health_status
