"""
Database migration runner for interview system tables.
Executes SQL migration files against the SQLite database.
"""
import sqlite3
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = Path("craftconnect.db")
MIGRATIONS_DIR = Path("migrations")

def run_migration(sql_file: Path):
    """Execute a SQL migration file."""
    logger.info(f"Running migration: {sql_file.name}")
    
    with open(sql_file, 'r', encoding='utf-8') as f:
        sql_script = f.read()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.executescript(sql_script)
        conn.commit()
        logger.info(f"✓ Migration {sql_file.name} completed successfully")
        return True
    except Exception as e:
        logger.error(f"✗ Migration {sql_file.name} failed: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def main():
    """Run all interview system migrations."""
    migrations = [
        MIGRATIONS_DIR / "001_create_interview_tables.sql",
        MIGRATIONS_DIR / "002_seed_interview_questions.sql"
    ]
    
    logger.info("=" * 60)
    logger.info("Interview System Database Migration")
    logger.info("=" * 60)
    
    success_count = 0
    for migration_file in migrations:
        if not migration_file.exists():
            logger.error(f"Migration file not found: {migration_file}")
            continue
        
        if run_migration(migration_file):
            success_count += 1
    
    logger.info("=" * 60)
    logger.info(f"Completed: {success_count}/{len(migrations)} migrations successful")
    logger.info("=" * 60)
    
    # Verify tables were created
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'interview%'")
    tables = cursor.fetchall()
    
    logger.info(f"\nCreated tables: {[t[0] for t in tables]}")
    
    # Verify questions were inserted
    cursor.execute("SELECT COUNT(*) FROM interview_questions")
    question_count = cursor.fetchone()[0]
    logger.info(f"Inserted questions: {question_count}")
    
    conn.close()

if __name__ == "__main__":
    main()
