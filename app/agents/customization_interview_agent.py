"""
Customization Interview Agent
Orchestrates sequential voice interview for product customization.

CRITICAL: This agent enforces SEQUENTIAL processing.
Question N+1 cannot load until Question N is fully processed and validated.
"""
import logging
import os
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
import asyncio

from app.agents.base_agent import BaseAgent
from app.agents.conversation_agent import ConversationAgent
from app.database.interview_db import (
    create_interview_session,
    get_interview_session,
    update_session_question_index,
    get_question_by_order,
    save_answer,
    get_session_answers,
    mark_session_complete
)

logger = logging.getLogger(__name__)


# Custom Exceptions
class SessionNotFoundException(Exception):
    """Raised when interview session is not found."""
    pass


class InvalidQuestionException(Exception):
    """Raised when question doesn't match current session state."""
    pass


class TranscriptionException(Exception):
    """Raised when STT transcription fails."""
    pass


class InsufficientAnswersException(Exception):
    """Raised when interview has fewer than minimum required answers."""
    pass


class CustomizationInterviewAgent(BaseAgent):
    """
    Orchestrates sequential voice interview for product customization.
    
    CRITICAL: This agent enforces SEQUENTIAL processing.
    Question N+1 cannot load until Question N is fully processed and validated.
    """
    
    AGENT_NAME = "CustomizationInterviewAgent"
    AGENT_VERSION = "v1.0"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.conversation_agent = ConversationAgent()  # Reuse existing STT/TTS
        self.confidence_threshold = 0.55  # Raised from 0.10 — filters out weak STT transcriptions
        self.audio_base_path = "audio/questions/"
        self.total_questions = 5
        self.minimum_answers = 5  # Require all questions for listing
        logger.info(f"{self.AGENT_NAME} initialized (confidence_threshold={self.confidence_threshold})")
    
    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute method required by BaseAgent.
        Routes to appropriate method based on action.
        """
        action = inputs.get('action')
        
        if action == 'initialize':
            return await self.initialize_session(
                language=inputs.get('language'),
                artisan_id=inputs.get('artisan_id')
            )
        elif action == 'process_answer':
            return await self.process_answer(
                session_id=inputs.get('session_id'),
                question_id=inputs.get('question_id'),
                audio_file=inputs.get('audio_file')
            )
        elif action == 'complete':
            return await self.complete_interview(
                session_id=inputs.get('session_id')
            )
        elif action == 'get_current':
            return await self.get_current_question(
                session_id=inputs.get('session_id')
            )
        else:
            raise ValueError(f"Invalid action: {action}")
    
    async def initialize_session(
        self, 
        language: str, 
        artisan_id: str = None
    ) -> Dict[str, Any]:
        """
        Creates new interview session and returns first question with audio.
        
        Steps:
        1. Validate language ('hi' or 'kn')
        2. Create session in database
        3. Get first question (order_index=0)
        4. Get audio file path for first question
        5. Return session data + first question
        
        Args:
            language: 'hi' or 'kn'
            artisan_id: Optional artisan identifier
            
        Returns:
            {
                'session_id': str,
                'language': str,
                'total_questions': 5,
                'current_question': {
                    'index': 0,
                    'id': str,
                    'text_native': str,
                    'text_english': str,
                    'audio_url': str,
                    'category': str
                }
            }
            
        Raises:
            ValueError if language is not 'hi' or 'kn'
        """
        # 1. Validate language
        if language not in ['hi', 'kn', 'en']:
            raise ValueError(f"Invalid language: {language}. Must be 'hi', 'kn' or 'en'")
        
        logger.info(f"Initializing interview session (language={language}, artisan={artisan_id})")
        
        # 2. Create session in database
        session = create_interview_session(language=language, artisan_id=artisan_id)
        session_id = session['session_id']
        
        # 3. Get first question
        first_question = get_question_by_order(0)
        if not first_question:
            raise Exception("Failed to retrieve first question from database")
        
        # 4. Get audio URL
        audio_url = self._get_audio_url(first_question['id'], language)
        
        # 5. Format response
        if language == 'hi':
            lang_text_key = 'hindi_text'
        elif language == 'kn':
            lang_text_key = 'kannada_text'
        else:
            lang_text_key = 'english_text'
        
        result = {
            'session_id': session_id,
            'language': language,
            'total_questions': self.total_questions,
            'current_question': {
                'index': 0,
                'id': first_question['id'],
                'text_native': first_question[lang_text_key],
                'text_english': first_question['english_text'],
                'audio_url': audio_url,
                'category': first_question['category']
            }
        }
        
        logger.info(f"Session initialized: {session_id}, first question: {first_question['id']}")
        return result
    
    async def process_answer(
        self, 
        session_id: str, 
        question_id: str, 
        audio_file_path: str
    ) -> Dict[str, Any]:
        """
        SYNCHRONOUS/BLOCKING processing of artisan's voice answer.
        
        This method MUST complete ALL steps before returning:
        1. STT transcription → 2. Confidence check → 3. Translation → 
        4. Database storage → 5. Next question preparation
        
        NO parallelization. NO background jobs. SEQUENTIAL execution only.
        
        Args:
            session_id: UUID of the interview session
            question_id: ID of question being answered
            audio_file_path: Path to saved audio file
            
        Returns (Success - confidence >= 0.70):
            {
                'status': 'success',
                'transcription': {
                    'native': str,
                    'confidence': float
                },
                'translation': {
                    'english': str
                },
                'next_question': {...} | None
            }
            
        Returns (Retry Required - confidence < 0.70):
            {
                'status': 'retry_required',
                'error': 'low_confidence',
                'message': str,
                'confidence': float,
                'transcription': str
            }
        """
        logger.info(f"Processing answer: session={session_id}, question={question_id}")
        
        # 1. Retrieve session from database
        session = get_interview_session(session_id)
        if not session:
            raise SessionNotFoundException(f"Session not found: {session_id}")
        
        if session['status'] != 'in_progress':
            raise InvalidQuestionException(f"Session is not in progress: {session['status']}")
        
        # 2. Verify question_id matches current_question_index
        current_index = session['current_question_index']
        current_question = get_question_by_order(current_index)
        
        is_retry = False
        if not current_question or current_question['id'] != question_id:
            # Check if this is a retry of the previous question
            if current_index > 0:
                prev_question = get_question_by_order(current_index - 1)
                if prev_question and prev_question['id'] == question_id:
                    current_question = prev_question
                    is_retry = True
                else:
                    raise InvalidQuestionException(
                        f"Question mismatch. Expected {current_question['id'] if current_question else 'None'}, got {question_id}"
                    )
            else:
                raise InvalidQuestionException(
                    f"Question mismatch. Expected {current_question['id'] if current_question else 'None'}, got {question_id}"
                )
        
        # 5. Call STT - WAIT for result (Run in ThreadPool)
        lang_code = session['language']
        logger.info(f"Transcribing audio (language={lang_code})...")
        
        loop = asyncio.get_event_loop()
        stt_result = await loop.run_in_executor(
            None,
            lambda: self.conversation_agent.stt_service.transcribe(
                audio_path=audio_file_path,
                language=lang_code
            )
        )
        
        if not stt_result or not stt_result.get('text'):
            raise TranscriptionException("STT transcription failed")
        
        native_text = stt_result['text']
        confidence = stt_result.get('confidence', 0.0)
        
        logger.info(f"Transcription complete: confidence={confidence:.2f}")
        
        # 4. Check confidence score
        if confidence < self.confidence_threshold:
            logger.warning(f"Low confidence ({confidence:.2f} < {self.confidence_threshold}), requesting retry")
            return {
                'status': 'retry_required',
                'error': 'low_confidence',
                'message': f"We couldn't hear you clearly (confidence: {confidence:.0%}). Please try again.",
                'confidence': confidence,
                'transcription': native_text  # Show what was heard
            }
        
        # 5. Translate to English - WAIT for result (Run in ThreadPool)
        logger.info("Translating answer to English...")
        if lang_code == 'en':
            # English path — no translation
            # STT output IS the english text
            english_translation = native_text
        else:
            # Hindi/Kannada path
            # LLM translates to English
            english_translation = await self._translate_answer(
                native_text=native_text,
                language=lang_code,
                question_context=current_question['english_text']
            )
        
        logger.info(f"Translation complete: {english_translation[:50]}...")
        
        # 6. Save answer to database
        answer_id = save_answer(
            session_id=session_id,
            question_id=question_id,
            native_text=native_text,
            english_translation=english_translation,
            confidence_score=confidence,
            audio_path=audio_file_path
        )
        
        logger.info(f"Answer saved: answer_id={answer_id}")
        
        # 7. Increment session.current_question_index (skip if retry)
        if not is_retry:
            new_index = current_index + 1
            update_session_question_index(session_id, new_index)
        else:
            new_index = current_index
        
        # 8. Check if more questions remain
        next_question_data = None
        if new_index < self.total_questions:
            next_question = get_question_by_order(new_index)
            if next_question:
                audio_url = self._get_audio_url(next_question['id'], lang_code)
                if lang_code == 'hi':
                    lang_text_key = 'hindi_text'
                elif lang_code == 'kn':
                    lang_text_key = 'kannada_text'
                else:
                    lang_text_key = 'english_text'
                
                next_question_data = {
                    'index': new_index,
                    'id': next_question['id'],
                    'text_native': next_question[lang_text_key],
                    'text_english': next_question['english_text'],
                    'audio_url': audio_url,
                    'category': next_question['category']
                }
                logger.info(f"Next question prepared: {next_question['id']}")
        else:
            logger.info("All questions completed")
        
        # 9. Return complete response
        return {
            'status': 'success',
            'transcription': {
                'native': native_text,
                'confidence': confidence
            },
            'translation': {
                'english': english_translation
            },
            'next_question': next_question_data
        }
    
    async def complete_interview(self, session_id: str) -> Dict[str, Any]:
        """
        Finalizes interview and prepares data for listing generation.
        
        Steps:
        1. Retrieve session from database
        2. Verify session has at least 3 answers
        3. Mark session as 'completed'
        4. Retrieve all answers
        5. Format answers into CustomizationData structure
        6. Return comprehensive summary
        
        Args:
            session_id: Session identifier
            
        Returns:
            {
                'status': 'completed',
                'session_id': str,
                'answers_count': int,
                'customization_data': {...},
                'completed_at': timestamp
            }
            
        Raises:
            InsufficientAnswersException if fewer than 3 questions answered
        """
        logger.info(f"Completing interview: session={session_id}")
        
        # 1. Retrieve session
        session = get_interview_session(session_id)
        if not session:
            raise SessionNotFoundException(f"Session not found: {session_id}")
        
        # 2. Retrieve all answers
        answers = get_session_answers(session_id)
        
        # 3. Verify minimum answers
        if len(answers) < self.minimum_answers:
            raise InsufficientAnswersException(
                f"Insufficient answers: {len(answers)} < {self.minimum_answers} required"
            )
        
        logger.info(f"Found {len(answers)} answers")
        
        # 4. Mark session as completed
        mark_session_complete(session_id)
        
        # 5. Format answers into CustomizationData structure
        customization_data = {}
        for answer in answers:
            customization_data[answer['question_id']] = {
                'native': answer['native_text'],
                'english': answer['english_translation'],
                'confidence': answer['confidence_score'],
                'category': answer['category']
            }
        
        # 6. Get updated session for completed_at timestamp
        completed_session = get_interview_session(session_id)
        
        result = {
            'status': 'completed',
            'session_id': session_id,
            'answers_count': len(answers),
            'customization_data': customization_data,
            'completed_at': completed_session['completed_at']
        }
        
        logger.info(f"Interview completed: {len(answers)} answers collected")
        return result
    
    async def get_current_question(self, session_id: str) -> Dict[str, Any]:
        """
        Retrieves current question for session (for resume capability).
        
        Args:
            session_id: Session identifier
            
        Returns:
            {
                'session_id': str,
                'progress': {...},
                'current_question': {...}
            }
        """
        logger.info(f"Getting current question: session={session_id}")
        
        # 1. Retrieve session
        session = get_interview_session(session_id)
        if not session:
            raise SessionNotFoundException(f"Session not found: {session_id}")
        
        # 2. Get current question
        current_index = session['current_question_index']
        
        # Check if interview is already complete
        if current_index >= self.total_questions:
            return {
                'session_id': session_id,
                'status': 'completed',
                'progress': {
                    'current': self.total_questions,
                    'total': self.total_questions,
                    'answered': self.total_questions
                },
                'current_question': None
            }
        
        current_question = get_question_by_order(current_index)
        if not current_question:
            raise Exception(f"Failed to retrieve question at index {current_index}")
        
        # 3. Get audio URL
        lang_code = session['language']
        audio_url = self._get_audio_url(current_question['id'], lang_code)
        
        # 4. Get answered count
        answers = get_session_answers(session_id)
        answered_count = len(answers)
        
        # 5. Format response
        if lang_code == 'hi':
            lang_text_key = 'hindi_text'
        elif lang_code == 'kn':
            lang_text_key = 'kannada_text'
        else:
            lang_text_key = 'english_text'
        
        return {
            'session_id': session_id,
            'status': session['status'],
            'progress': {
                'current': current_index,
                'total': self.total_questions,
                'answered': answered_count
            },
            'current_question': {
                'index': current_index,
                'id': current_question['id'],
                'text_native': current_question[lang_text_key],
                'text_english': current_question['english_text'],
                'audio_url': audio_url,
                'category': current_question['category']
            }
        }
    
    def _get_audio_url(self, question_id: str, language: str) -> str:
        """
        Constructs audio file URL for a question.
        
        Format: /audio/questions/{language}_{question_id}.mp3
        Example: /audio/questions/hi_subject_matter.mp3
        
        Verifies file exists before returning path.
        """
        filename = f"{language}_{question_id}.mp3"
        file_path = Path(self.audio_base_path) / filename
        
        if not file_path.exists():
            logger.warning(f"Audio file not found: {file_path}")
            # Return path anyway - frontend will handle 404
        
        return f"/{self.audio_base_path}{filename}"
    
    async def _translate_answer(
        self, 
        native_text: str, 
        language: str, 
        question_context: str
    ) -> str:
        """
        Context-aware translation of artisan's answer.
        
        Uses ConversationAgent's LLM with enhanced prompt that:
        1. Includes the original question for context
        2. Preserves craft-specific terminology
        3. Maintains artisan's authentic voice
        4. Fixes grammar but keeps natural speech patterns
        
        Args:
            native_text: Artisan's answer in Hindi/Kannada
            language: Language code ('hi' or 'kn')
            question_context: Original question in English
            
        Returns:
            Translated English text
        """
        lang_name = "Hindi" if language == "hi" else "Kannada"
        
        prompt = f"""You are translating an artisan's answer about their handcrafted product.

Original Question (English): {question_context}
Artisan's Answer ({lang_name}): {native_text}

Translate to English while:
1. Preserving craft terms (e.g., "Madhubani", "mandala", "rangoli")
2. Maintaining the artisan's voice and emotion
3. Fixing grammar but keeping natural speech patterns
4. NOT adding information that isn't in the original
5. Being concise and clear

Return only the translated text as a single plain paragraph.
No markdown. No bullet points. No headers. No notes. No explanation.
Just the translation itself.

Translation:"""
        
        # Use LLM router directly (it's already async)
        response, _, _ = await self.conversation_agent.llm_router.generate_for_translation(
            prompt=prompt,
            max_tokens=300,
            temperature=0.1
        )
        
        translation = response.get('text', '').strip()
        
        # Clean up any markdown or extra formatting
        translation = translation.replace('```', '').strip()
        
        return translation
