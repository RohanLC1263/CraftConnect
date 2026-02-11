import sqlite3
from pathlib import Path
import os
import time

DB_PATH = Path("craftconnect.db")
AUDIO_BASE_PATH = "audio/questions/"

def check_db():
    print(f"Checking DB at {DB_PATH.absolute()}...")
    if not DB_PATH.exists():
        print("❌ DB file not found!")
        return

    try:
        start_time = time.time()
        conn = sqlite3.connect(DB_PATH, timeout=5)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Check questions table
        print("Querying interview_questions...")
        cursor.execute("SELECT count(*) FROM interview_questions")
        count = cursor.fetchone()[0]
        print(f"✅ Total questions: {count}")
        
        cursor.execute("SELECT order_index, id, hindi_text, kannada_text FROM interview_questions ORDER BY order_index")
        rows = cursor.fetchall()
        for row in rows:
            print(f"  Q{row['order_index']}: {row['id']}")
            print(f"     Hindi: {'✅ Present' if row['hindi_text'] else '❌ Missing'}")
            print(f"     Kannada: {'✅ Present' if row['kannada_text'] else '❌ Missing'}")
            
            # Check audio files
            for lang in ['hi', 'kn']:
                filename = f"{lang}_{row['id']}.mp3"
                path = Path(AUDIO_BASE_PATH) / filename
                if path.exists():
                    print(f"     Audio ({lang}): ✅ {path}")
                else:
                    print(f"     Audio ({lang}): ❌ Missing {path}")

        # Check write access
        print("\nChecking write access (creating dummy session)...")
        try:
            cursor.execute("BEGIN IMMEDIATE")
            # We won't actually insert, just checking lock
            cursor.execute("ROLLBACK")
            print("✅ Write access confirmed (DB not locked)")
        except sqlite3.OperationalError as e:
            print(f"❌ Write failed (DB Locked?): {e}")

        elapsed = time.time() - start_time
        print(f"\nCheck completed in {elapsed:.2f}s")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        if 'conn' in locals(): conn.close()

if __name__ == "__main__":
    check_db()
