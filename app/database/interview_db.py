"""
Interview Database Helper Functions
Provides CRUD operations for interview sessions, questions, and answers.
"""
import sqlite3
import uuid
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

DB_PATH = Path("craftconnect.db")


def _get_connection():
    """Get database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_interview_session(language: str, artisan_id: str = None) -> Dict[str, Any]:
    """
    Creates new interview session.
    
    Args:
        language: 'hi' or 'kn'
        artisan_id: Optional artisan identifier
        
    Returns:
        {'session_id': str, 'created_at': timestamp, 'language': str}
    """
    if language not in ['hi', 'kn']:
        raise ValueError(f"Invalid language: {language}. Must be 'hi' or 'kn'")
    
    session_id = f"interview_{uuid.uuid4().hex[:12]}"
    created_at = datetime.now(timezone.utc).isoformat()
    
    conn = _get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO interview_sessions 
            (session_id, artisan_id, language, current_question_index, status, created_at, updated_at)
            VALUES (?, ?, ?, 0, 'in_progress', ?, ?)
        """, (session_id, artisan_id, language, created_at, created_at))
        
        conn.commit()
        logger.info(f"Created interview session: {session_id} (language: {language})")
        
        return {
            'session_id': session_id,
            'created_at': created_at,
            'language': language,
            'status': 'in_progress',
            'current_question_index': 0
        }
    except Exception as e:
        logger.error(f"Failed to create interview session: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def get_interview_session(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves session by ID.
    
    Args:
        session_id: Session identifier
        
    Returns:
        Session data dict or None if not found
    """
    conn = _get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT session_id, artisan_id, language, current_question_index, 
                   status, created_at, updated_at, completed_at
            FROM interview_sessions
            WHERE session_id = ?
        """, (session_id,))
        
        row = cursor.fetchone()
        
        if not row:
            logger.warning(f"Interview session not found: {session_id}")
            return None
        
        return dict(row)
    except Exception as e:
        logger.error(f"Failed to get interview session: {e}")
        return None
    finally:
        conn.close()


def update_session_question_index(session_id: str, new_index: int) -> bool:
    """
    Updates current_question_index for session.
    
    Args:
        session_id: Session identifier
        new_index: New question index (0-4)
        
    Returns:
        True if successful, False otherwise
    """
    if not 0 <= new_index <= 5:  # Allow 5 for completion
        raise ValueError(f"Invalid question index: {new_index}. Must be 0-5")
    
    conn = _get_connection()
    cursor = conn.cursor()
    
    try:
        updated_at = datetime.now(timezone.utc).isoformat()
        
        cursor.execute("""
            UPDATE interview_sessions
            SET current_question_index = ?, updated_at = ?
            WHERE session_id = ?
        """, (new_index, updated_at, session_id))
        
        conn.commit()
        
        if cursor.rowcount == 0:
            logger.warning(f"No session found to update: {session_id}")
            return False
        
        logger.info(f"Updated session {session_id} to question index {new_index}")
        return True
    except Exception as e:
        logger.error(f"Failed to update session question index: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_question_by_order(order_index: int) -> Optional[Dict[str, Any]]:
    """
    Retrieves question by order (0-4).
    
    Args:
        order_index: Question order (0-4)
        
    Returns:
        Question data with all language texts, or None if not found
    """
    if not 0 <= order_index <= 4:
        raise ValueError(f"Invalid order_index: {order_index}. Must be 0-4")
    
    conn = _get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id, order_index, category, english_text, hindi_text, kannada_text
            FROM interview_questions
            WHERE order_index = ?
        """, (order_index,))
        
        row = cursor.fetchone()
        
        if not row:
            logger.warning(f"Question not found for order_index: {order_index}")
            return None
        
        return dict(row)
    except Exception as e:
        logger.error(f"Failed to get question by order: {e}")
        return None
    finally:
        conn.close()


def save_answer(
    session_id: str, 
    question_id: str, 
    native_text: str, 
    english_translation: str, 
    confidence_score: float, 
    audio_path: str = None
) -> Optional[int]:
    """
    Saves answer to database.
    
    Args:
        session_id: Session identifier
        question_id: Question identifier (e.g., 'subject_matter')
        native_text: Transcribed answer in Hindi/Kannada
        english_translation: Translated answer in English
        confidence_score: STT confidence (0.0-1.0)
        audio_path: Optional path to audio file
        
    Returns:
        Answer ID if successful, None otherwise
    """
    if not 0.0 <= confidence_score <= 1.0:
        raise ValueError(f"Invalid confidence_score: {confidence_score}. Must be 0.0-1.0")
    
    conn = _get_connection()
    cursor = conn.cursor()
    
    try:
        created_at = datetime.now(timezone.utc).isoformat()
        
        cursor.execute("""
            INSERT INTO interview_answers
            (session_id, question_id, native_text, english_translation, 
             confidence_score, audio_file_path, retry_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?)
        """, (session_id, question_id, native_text, english_translation, 
              confidence_score, audio_path, created_at))
        
        conn.commit()
        answer_id = cursor.lastrowid
        
        logger.info(f"Saved answer {answer_id} for session {session_id}, question {question_id}")
        return answer_id
    except Exception as e:
        logger.error(f"Failed to save answer: {e}")
        conn.rollback()
        return None
    finally:
        conn.close()


def get_session_answers(session_id: str) -> List[Dict[str, Any]]:
    """
    Retrieves all answers for a session.
    
    Args:
        session_id: Session identifier
        
    Returns:
        List of answer dictionaries
    """
    conn = _get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT a.id, a.session_id, a.question_id, a.native_text, 
                   a.english_translation, a.confidence_score, a.audio_file_path,
                   a.retry_count, a.created_at, q.category, q.order_index
            FROM interview_answers a
            JOIN interview_questions q ON a.question_id = q.id
            WHERE a.session_id = ?
            ORDER BY q.order_index ASC
        """, (session_id,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except Exception as e:
        logger.error(f"Failed to get session answers: {e}")
        return []
    finally:
        conn.close()


def mark_session_complete(session_id: str) -> bool:
    """
    Updates session status to 'completed' and sets completed_at timestamp.
    
    Args:
        session_id: Session identifier
        
    Returns:
        True if successful, False otherwise
    """
    conn = _get_connection()
    cursor = conn.cursor()
    
    try:
        completed_at = datetime.now(timezone.utc).isoformat()
        
        cursor.execute("""
            UPDATE interview_sessions
            SET status = 'completed', completed_at = ?, updated_at = ?
            WHERE session_id = ?
        """, (completed_at, completed_at, session_id))
        
        conn.commit()
        
        if cursor.rowcount == 0:
            logger.warning(f"No session found to mark complete: {session_id}")
            return False
        
        logger.info(f"Marked session {session_id} as completed")
        return True
    except Exception as e:
        logger.error(f"Failed to mark session complete: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_all_questions() -> List[Dict[str, Any]]:
    """
    Retrieves all questions ordered by order_index.
    
    Returns:
        List of all question dictionaries
    """
    conn = _get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id, order_index, category, english_text, hindi_text, kannada_text
            FROM interview_questions
            ORDER BY order_index ASC
        """)
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except Exception as e:
        logger.error(f"Failed to get all questions: {e}")
        return []
    finally:
        conn.close()
