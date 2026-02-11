
import sqlite3
from pathlib import Path

DB_PATH = Path("craftconnect.db")

def get_questions():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT order_index, id, english_text, hindi_text, kannada_text FROM interview_questions ORDER BY order_index ASC;")
        rows = cursor.fetchall()
        for row in rows:
            print(f"Index: {row['order_index']}")
            print(f"ID: {row['id']}")
            print(f"English: {row['english_text']}")
            print(f"Hindi: {row['hindi_text']}")
            print(f"Kannada: {row['kannada_text']}")
            print("-" * 20)
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    get_questions()
