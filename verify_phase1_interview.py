"""
Phase 1 Verification Test Suite
Comprehensive tests for interview system database and audio files.
"""
import sys
from pathlib import Path
import logging

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.database.interview_db import (
    create_interview_session,
    get_interview_session,
    update_session_question_index,
    get_question_by_order,
    save_answer,
    get_session_answers,
    mark_session_complete,
    get_all_questions
)

logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


def test_database_tables():
    """Test 1: Verify database tables exist."""
    logger.info("=" * 70)
    logger.info("TEST 1: Database Tables")
    logger.info("=" * 70)
    
    import sqlite3
    conn = sqlite3.connect("craftconnect.db")
    cursor = conn.cursor()
    
    # Check for interview tables
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name LIKE 'interview%'
        ORDER BY name
    """)
    tables = [row[0] for row in cursor.fetchall()]
    
    expected_tables = ['interview_answers', 'interview_questions', 'interview_sessions']
    
    logger.info(f"Expected tables: {expected_tables}")
    logger.info(f"Found tables: {tables}")
    
    if tables == expected_tables:
        logger.info("✓ All 3 interview tables exist")
        conn.close()
        return True
    else:
        logger.error("✗ Table mismatch!")
        conn.close()
        return False


def test_question_data():
    """Test 2: Verify question data was inserted."""
    logger.info("\n" + "=" * 70)
    logger.info("TEST 2: Question Data")
    logger.info("=" * 70)
    
    questions = get_all_questions()
    
    logger.info(f"Found {len(questions)} questions in database")
    
    if len(questions) != 5:
        logger.error(f"✗ Expected 5 questions, found {len(questions)}")
        return False
    
    logger.info("✓ Correct number of questions (5)")
    
    # Verify each question has all required fields
    required_fields = ['id', 'order_index', 'category', 'english_text', 'hindi_text', 'kannada_text']
    
    for q in questions:
        logger.info(f"\nQuestion {q['order_index']}: {q['id']}")
        logger.info(f"  Category: {q['category']}")
        logger.info(f"  English: {q['english_text'][:50]}...")
        logger.info(f"  Hindi: {q['hindi_text'][:50]}...")
        logger.info(f"  Kannada: {q['kannada_text'][:50]}...")
        
        for field in required_fields:
            if field not in q or q[field] is None:
                logger.error(f"✗ Missing field: {field}")
                return False
    
    logger.info("\n✓ All questions have required fields")
    return True


def test_audio_files():
    """Test 3: Verify audio files were generated."""
    logger.info("\n" + "=" * 70)
    logger.info("TEST 3: Audio Files")
    logger.info("=" * 70)
    
    audio_dir = Path("audio/questions")
    
    if not audio_dir.exists():
        logger.error(f"✗ Audio directory does not exist: {audio_dir}")
        return False
    
    logger.info(f"Audio directory: {audio_dir.absolute()}")
    
    # Expected files: 5 questions × 2 languages = 10 files
    expected_files = [
        'hi_subject_matter.mp3', 'kn_subject_matter.mp3',
        'hi_special_technique.mp3', 'kn_special_technique.mp3',
        'hi_time_investment.mp3', 'kn_time_investment.mp3',
        'hi_personal_inspiration.mp3', 'kn_personal_inspiration.mp3',
        'hi_unique_elements.mp3', 'kn_unique_elements.mp3'
    ]
    
    found_files = list(audio_dir.glob("*.mp3"))
    found_filenames = [f.name for f in found_files]
    
    logger.info(f"Expected {len(expected_files)} audio files")
    logger.info(f"Found {len(found_files)} audio files")
    
    missing_files = set(expected_files) - set(found_filenames)
    extra_files = set(found_filenames) - set(expected_files)
    
    if missing_files:
        logger.error(f"✗ Missing files: {missing_files}")
        return False
    
    if extra_files:
        logger.warning(f"⚠ Extra files: {extra_files}")
    
    # Verify each file has content
    for audio_file in found_files:
        size_kb = audio_file.stat().st_size / 1024
        if size_kb < 1:
            logger.error(f"✗ File too small (likely empty): {audio_file.name}")
            return False
        logger.info(f"  ✓ {audio_file.name} ({size_kb:.1f} KB)")
    
    logger.info("\n✓ All 10 audio files exist and have content")
    return True


def test_database_functions():
    """Test 4: Verify database helper functions work."""
    logger.info("\n" + "=" * 70)
    logger.info("TEST 4: Database Helper Functions")
    logger.info("=" * 70)
    
    try:
        # Test 1: Create session
        logger.info("\n1. Testing create_interview_session()...")
        session = create_interview_session(language='hi', artisan_id='test_artisan_123')
        logger.info(f"   ✓ Created session: {session['session_id']}")
        
        # Test 2: Get session
        logger.info("\n2. Testing get_interview_session()...")
        retrieved = get_interview_session(session['session_id'])
        if retrieved and retrieved['session_id'] == session['session_id']:
            logger.info(f"   ✓ Retrieved session: {retrieved['session_id']}")
        else:
            logger.error("   ✗ Failed to retrieve session")
            return False
        
        # Test 3: Get question
        logger.info("\n3. Testing get_question_by_order()...")
        question = get_question_by_order(0)
        if question and question['id'] == 'subject_matter':
            logger.info(f"   ✓ Retrieved question: {question['id']}")
        else:
            logger.error("   ✗ Failed to retrieve question")
            return False
        
        # Test 4: Save answer
        logger.info("\n4. Testing save_answer()...")
        answer_id = save_answer(
            session_id=session['session_id'],
            question_id='subject_matter',
            native_text='यह एक परीक्षण उत्तर है',
            english_translation='This is a test answer',
            confidence_score=0.95,
            audio_path='/test/audio.mp3'
        )
        if answer_id:
            logger.info(f"   ✓ Saved answer with ID: {answer_id}")
        else:
            logger.error("   ✗ Failed to save answer")
            return False
        
        # Test 5: Get session answers
        logger.info("\n5. Testing get_session_answers()...")
        answers = get_session_answers(session['session_id'])
        if len(answers) == 1 and answers[0]['question_id'] == 'subject_matter':
            logger.info(f"   ✓ Retrieved {len(answers)} answer(s)")
        else:
            logger.error("   ✗ Failed to retrieve answers")
            return False
        
        # Test 6: Update question index
        logger.info("\n6. Testing update_session_question_index()...")
        if update_session_question_index(session['session_id'], 1):
            updated_session = get_interview_session(session['session_id'])
            if updated_session['current_question_index'] == 1:
                logger.info(f"   ✓ Updated question index to 1")
            else:
                logger.error("   ✗ Question index not updated")
                return False
        else:
            logger.error("   ✗ Failed to update question index")
            return False
        
        # Test 7: Mark session complete
        logger.info("\n7. Testing mark_session_complete()...")
        if mark_session_complete(session['session_id']):
            completed_session = get_interview_session(session['session_id'])
            if completed_session['status'] == 'completed' and completed_session['completed_at']:
                logger.info(f"   ✓ Marked session as completed")
            else:
                logger.error("   ✗ Session not marked as completed")
                return False
        else:
            logger.error("   ✗ Failed to mark session complete")
            return False
        
        logger.info("\n✓ All database helper functions working correctly")
        return True
        
    except Exception as e:
        logger.error(f"\n✗ Database function test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all verification tests."""
    logger.info("\n" + "=" * 70)
    logger.info("PHASE 1 VERIFICATION TEST SUITE")
    logger.info("=" * 70)
    
    tests = [
        ("Database Tables", test_database_tables),
        ("Question Data", test_question_data),
        ("Audio Files", test_audio_files),
        ("Database Functions", test_database_functions)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"\n✗ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "=" * 70)
    logger.info("TEST SUMMARY")
    logger.info("=" * 70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        logger.info(f"{status}: {test_name}")
    
    logger.info("=" * 70)
    logger.info(f"TOTAL: {passed}/{total} tests passed")
    logger.info("=" * 70)
    
    if passed == total:
        logger.info("\n🎉 Phase 1 Implementation: VERIFIED SUCCESSFULLY!")
        return True
    else:
        logger.error(f"\n⚠️  {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
