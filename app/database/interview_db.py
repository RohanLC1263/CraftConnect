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

import os

logger = logging.getLogger(__name__)

# Use data directory from environment so it works in Docker (/app/data is writable)
DATA_DIR = Path(os.getenv("CRAFTCONNECT_DATA_DIR", "data"))
DB_PATH = DATA_DIR / "craftconnect.db"
_DB_READY = False

DEFAULT_QUESTIONS = [
    (
        "subject_matter",
        0,
        "subject",
        "What is depicted in this painting? What story does it tell?",
        "\u0907\u0938 \u092a\u0947\u0902\u091f\u093f\u0902\u0917 \u092e\u0947\u0902 \u0915\u094d\u092f\u093e \u0926\u093f\u0916\u093e\u092f\u093e \u0917\u092f\u093e \u0939\u0948? \u092f\u0939 \u0915\u094c\u0928 \u0938\u0940 \u0915\u0939\u093e\u0928\u0940 \u092c\u0924\u093e\u0924\u0940 \u0939\u0948?",
        "\u0c88 \u0c9a\u0cbf\u0ca4\u0ccd\u0cb0\u0ca6\u0cb2\u0ccd\u0cb2\u0cbf \u0c8f\u0ca8\u0cc1 \u0ca4\u0ccb\u0cb0\u0cbf\u0cb8\u0cb2\u0cbe\u0c97\u0cbf\u0ca6\u0cc6? \u0c87\u0ca6\u0cc1 \u0caf\u0cbe\u0cb5 \u0c95\u0ca5\u0cc6\u0caf\u0ca8\u0ccd\u0ca8\u0cc1 \u0cb9\u0cc7\u0cb3\u0cc1\u0ca4\u0ccd\u0ca4\u0ca6\u0cc6?",
    ),
    (
        "special_technique",
        1,
        "technique",
        "What special techniques or methods did you use in this painting?",
        "\u0907\u0938 \u092a\u0947\u0902\u091f\u093f\u0902\u0917 \u092e\u0947\u0902 \u0906\u092a\u0928\u0947 \u0915\u094c\u0928 \u0938\u0940 \u0916\u093e\u0938 \u0924\u0915\u0928\u0940\u0915 \u092f\u093e \u0935\u093f\u0927\u093f \u0915\u093e \u0907\u0938\u094d\u0924\u0947\u092e\u093e\u0932 \u0915\u093f\u092f\u093e?",
        "\u0c88 \u0c9a\u0cbf\u0ca4\u0ccd\u0cb0\u0ca6\u0cb2\u0ccd\u0cb2\u0cbf \u0ca8\u0cc0\u0cb5\u0cc1 \u0caf\u0cbe\u0cb5 \u0cb5\u0cbf\u0cb6\u0cc7\u0cb7 \u0ca4\u0c82\u0ca4\u0ccd\u0cb0 \u0c85\u0ca5\u0cb5\u0cbe \u0cb5\u0cbf\u0ca7\u0cbe\u0ca8\u0cb5\u0ca8\u0ccd\u0ca8\u0cc1 \u0cac\u0cb3\u0cb8\u0cbf\u0ca6\u0ccd\u0ca6\u0cc0\u0cb0\u0cbf?",
    ),
    (
        "time_investment",
        2,
        "time",
        "How long did it take you to create this piece?",
        "\u0907\u0938 \u0915\u0932\u093e\u0915\u0943\u0924\u093f \u0915\u094b \u092c\u0928\u093e\u0928\u0947 \u092e\u0947\u0902 \u0906\u092a\u0915\u094b \u0915\u093f\u0924\u0928\u093e \u0938\u092e\u092f \u0932\u0917\u093e?",
        "\u0c88 \u0c95\u0cb2\u0cbe\u0c95\u0cc3\u0ca4\u0cbf\u0caf\u0ca8\u0ccd\u0ca8\u0cc1 \u0cb0\u0c9a\u0cbf\u0cb8\u0cb2\u0cc1 \u0ca8\u0cbf\u0cae\u0c97\u0cc6 \u0c8e\u0cb7\u0ccd\u0c9f\u0cc1 \u0cb8\u0cae\u0caf \u0ca4\u0cc6\u0c97\u0cc6\u0ca6\u0cc1\u0c95\u0cca\u0c82\u0ca1\u0cbf\u0ca4\u0cc1?",
    ),
    (
        "personal_inspiration",
        3,
        "story",
        "What inspired you to create this specific piece? Is there a personal story?",
        "\u0907\u0938 \u0935\u093f\u0936\u0947\u0937 \u0915\u0932\u093e\u0915\u0943\u0924\u093f \u0915\u094b \u092c\u0928\u093e\u0928\u0947 \u0915\u0947 \u0932\u093f\u090f \u0906\u092a\u0915\u094b \u0915\u093f\u0938 \u092c\u093e\u0924 \u0928\u0947 \u092a\u094d\u0930\u0947\u0930\u093f\u0924 \u0915\u093f\u092f\u093e? \u0915\u094d\u092f\u093e \u0915\u094b\u0908 \u0935\u094d\u092f\u0915\u094d\u0924\u093f\u0917\u0924 \u0915\u0939\u093e\u0928\u0940 \u0939\u0948?",
        "\u0c88 \u0ca8\u0cbf\u0cb0\u0ccd\u0ca6\u0cbf\u0cb7\u0ccd\u0c9f \u0c95\u0cb2\u0cbe\u0c95\u0cc3\u0ca4\u0cbf\u0caf\u0ca8\u0ccd\u0ca8\u0cc1 \u0cb0\u0c9a\u0cbf\u0cb8\u0cb2\u0cc1 \u0ca8\u0cbf\u0cae\u0c97\u0cc6 \u0c8f\u0ca8\u0cc1 \u0caa\u0ccd\u0cb0\u0cc7\u0cb0\u0ca3\u0cc6 \u0ca8\u0cc0\u0ca1\u0cbf\u0ca4\u0cc1? \u0cb5\u0cc8\u0caf\u0c95\u0ccd\u0ca4\u0cbf\u0c95 \u0c95\u0ca5\u0cc6 \u0c87\u0ca6\u0cc6\u0caf\u0cc7?",
    ),
    (
        "unique_elements",
        4,
        "uniqueness",
        "What makes this painting unique or different from others?",
        "\u092f\u0939 \u092a\u0947\u0902\u091f\u093f\u0902\u0917 \u0926\u0942\u0938\u0930\u094b\u0902 \u0938\u0947 \u0905\u0932\u0917 \u092f\u093e \u0916\u093e\u0938 \u0915\u094d\u092f\u094b\u0902 \u0939\u0948?",
        "\u0c88 \u0c9a\u0cbf\u0ca4\u0ccd\u0cb0\u0cb5\u0ca8\u0ccd\u0ca8\u0cc1 \u0c87\u0ca4\u0cb0\u0cb0\u0cbf\u0c97\u0cbf\u0c82\u0ca4 \u0cb5\u0cbf\u0cb6\u0cbf\u0cb7\u0ccd\u0c9f \u0c85\u0ca5\u0cb5\u0cbe \u0cb5\u0cbf\u0cad\u0cbf\u0ca8\u0ccd\u0ca8\u0cb5\u0cbe\u0c97\u0cbf\u0cb8\u0cc1\u0cb5\u0cc1\u0ca6\u0cc1 \u0caf\u0cbe\u0cb5\u0cc1\u0ca6\u0cc1?",
    ),
]


def init_database() -> None:
    """Initialize interview schema and seed default questions."""
    global _DB_READY

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS interview_sessions (
                session_id TEXT PRIMARY KEY,
                artisan_id TEXT,
                language TEXT NOT NULL,
                current_question_index INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'in_progress',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS interview_questions (
                id TEXT PRIMARY KEY,
                order_index INTEGER NOT NULL UNIQUE,
                category TEXT NOT NULL,
                english_text TEXT NOT NULL,
                hindi_text TEXT NOT NULL,
                kannada_text TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS interview_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                question_id TEXT NOT NULL,
                native_text TEXT NOT NULL,
                english_translation TEXT NOT NULL,
                confidence_score REAL NOT NULL,
                audio_file_path TEXT,
                retry_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES interview_sessions(session_id),
                FOREIGN KEY (question_id) REFERENCES interview_questions(id)
            )
        """)

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_interview_sessions_artisan_id ON interview_sessions(artisan_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_interview_answers_session_id ON interview_answers(session_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_interview_answers_question_id ON interview_answers(question_id)")

        cursor.execute("SELECT COUNT(*) FROM interview_questions")
        question_count = cursor.fetchone()[0]
        if question_count == 0:
            cursor.executemany("""
                INSERT INTO interview_questions
                (id, order_index, category, english_text, hindi_text, kannada_text)
                VALUES (?, ?, ?, ?, ?, ?)
            """, DEFAULT_QUESTIONS)
            logger.info("Seeded %s interview questions into %s", len(DEFAULT_QUESTIONS), DB_PATH)

        conn.commit()
        _DB_READY = True
        logger.info("Interview database initialized at %s", DB_PATH)
    finally:
        conn.close()


def _get_connection():
    """Get database connection with row factory."""
    if not _DB_READY:
        init_database()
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
    if language not in ['hi', 'kn', 'en']:
        raise ValueError(f"Invalid language: {language}. Must be 'hi', 'kn' or 'en'")
    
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
