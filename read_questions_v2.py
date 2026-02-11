
import sqlite3
import json
from pathlib import Path

DB_PATH = Path("craftconnect.db")

def get_questions():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT order_index, id, english_text, hindi_text, kannada_text FROM interview_questions ORDER BY order_index ASC;")
        rows = cursor.fetchall()
        questions = []
        for row in rows:
            questions.append({
                "index": row['order_index'],
                "id": row['id'],
                "english": row['english_text'],
                "hindi": row['hindi_text'],
                "kannada": row['kannada_text']
            })
        
        with open("questions.json", "w", encoding="utf-8") as f:
            json.dump(questions, f, ensure_ascii=False, indent=2)
        print("Successfully wrote to questions.json")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    get_questions()
