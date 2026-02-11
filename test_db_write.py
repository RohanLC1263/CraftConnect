
import sqlite3
import uuid
from datetime import datetime
import os

DB_PATH = "craftconnect.db"

def test_db_write():
    print(f"Testing DB write to {DB_PATH}...")
    try:
        conn = sqlite3.connect(DB_PATH, timeout=5)
        cursor = conn.cursor()
        
        session_id = f"test_{uuid.uuid4().hex[:8]}"
        created_at = datetime.now().isoformat()
        language = "hi"
        
        print(f"Attempting to insert session {session_id}...")
        cursor.execute("""
            INSERT INTO interview_sessions 
            (session_id, artisan_id, language, current_question_index, status, created_at, updated_at)
            VALUES (?, ?, ?, 0, 'in_progress', ?, ?)
        """, (session_id, "test_artisan", language, created_at, created_at))
        
        conn.commit()
        print("Commit successful.")
        conn.close()
        print("Connection closed.")
        
    except Exception as e:
        print(f"DB Write Failed: {e}")

if __name__ == "__main__":
    test_db_write()
