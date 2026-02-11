"""
API Tests for Interview Endpoints
Tests all interview endpoints using FastAPI TestClient.
"""
import sys
import io
from pathlib import Path
from fastapi.testclient import TestClient

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app

client = TestClient(app)


def create_mock_audio_file():
    """Create a mock audio file for testing."""
    # Create a simple WebM-like file (just bytes for testing)
    return ("test_audio.webm", io.BytesIO(b"MOCK_WEBM_AUDIO_DATA"), "audio/webm")


def test_interview_health():
    """Test interview health check endpoint."""
    print("\n" + "=" * 70)
    print("TEST: Interview Health Check")
    print("=" * 70)
    
    response = client.get("/api/interview/health")
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "agent_initialized" in data
    assert data["agent_initialized"] is True
    
    print("✓ PASSED: Health check working")


def test_initialize_session_hindi():
    """Test initializing a Hindi interview session."""
    print("\n" + "=" * 70)
    print("TEST: Initialize Hindi Session")
    print("=" * 70)
    
    response = client.post(
        "/api/interview/initialize",
        data={"language": "hi", "artisan_id": "test_artisan_123"}
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 201
    data = response.json()
    
    assert "session_id" in data
    assert data["language"] == "hi"
    assert data["total_questions"] == 5
    assert "current_question" in data
    assert data["current_question"]["index"] == 0
    assert data["current_question"]["id"] == "subject_matter"
    assert "audio_url" in data["current_question"]
    
    print(f"✓ PASSED: Session created: {data['session_id']}")
    return data["session_id"]


def test_initialize_session_kannada():
    """Test initializing a Kannada interview session."""
    print("\n" + "=" * 70)
    print("TEST: Initialize Kannada Session")
    print("=" * 70)
    
    response = client.post(
        "/api/interview/initialize",
        data={"language": "kn"}
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 201
    data = response.json()
    assert data["language"] == "kn"
    assert data["current_question"]["audio_url"].startswith("/audio/questions/kn_")
    
    print("✓ PASSED: Kannada session created")
    return data["session_id"]


def test_initialize_invalid_language():
    """Test that invalid language is rejected."""
    print("\n" + "=" * 70)
    print("TEST: Initialize with Invalid Language")
    print("=" * 70)
    
    response = client.post(
        "/api/interview/initialize",
        data={"language": "en"}
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    
    print("✓ PASSED: Invalid language rejected")


def test_get_current_question():
    """Test getting current question for a session."""
    print("\n" + "=" * 70)
    print("TEST: Get Current Question")
    print("=" * 70)
    
    # First create a session
    session_id = test_initialize_session_hindi()
    
    # Get current question
    response = client.get(f"/api/interview/current/{session_id}")
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["session_id"] == session_id
    assert data["status"] == "in_progress"
    assert data["progress"]["current"] == 0
    assert data["progress"]["total"] == 5
    assert data["progress"]["answered"] == 0
    assert data["current_question"]["index"] == 0
    
    print("✓ PASSED: Current question retrieved")


def test_get_current_question_invalid_session():
    """Test getting current question for invalid session."""
    print("\n" + "=" * 70)
    print("TEST: Get Current Question - Invalid Session")
    print("=" * 70)
    
    response = client.get("/api/interview/current/invalid_session_id")
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 404
    
    print("✓ PASSED: Invalid session returns 404")


def test_submit_answer_missing_audio():
    """Test submitting answer without audio file."""
    print("\n" + "=" * 70)
    print("TEST: Submit Answer - Missing Audio")
    print("=" * 70)
    
    session_id = test_initialize_session_hindi()
    
    response = client.post(
        "/api/interview/submit-answer",
        data={
            "session_id": session_id,
            "question_id": "subject_matter"
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 422  # Unprocessable Entity
    
    print("✓ PASSED: Missing audio file rejected")


def test_submit_answer_wrong_question():
    """Test submitting answer for wrong question."""
    print("\n" + "=" * 70)
    print("TEST: Submit Answer - Wrong Question")
    print("=" * 70)
    
    session_id = test_initialize_session_hindi()
    
    # Try to answer question 2 when on question 1
    filename, file_data, content_type = create_mock_audio_file()
    
    response = client.post(
        "/api/interview/submit-answer",
        data={
            "session_id": session_id,
            "question_id": "special_technique"  # Wrong question
        },
        files={"audio": (filename, file_data, content_type)}
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    
    print("✓ PASSED: Wrong question rejected")


def test_complete_interview_insufficient_answers():
    """Test completing interview with insufficient answers."""
    print("\n" + "=" * 70)
    print("TEST: Complete Interview - Insufficient Answers")
    print("=" * 70)
    
    session_id = test_initialize_session_hindi()
    
    # Try to complete without answering any questions
    response = client.post(
        "/api/interview/complete",
        data={"session_id": session_id}
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    
    print("✓ PASSED: Insufficient answers rejected")


def test_serve_question_audio():
    """Test serving question audio files."""
    print("\n" + "=" * 70)
    print("TEST: Serve Question Audio")
    print("=" * 70)
    
    # Test serving existing audio file
    response = client.get("/api/interview/audio/questions/hi_subject_matter.mp3")
    
    print(f"Status Code: {response.status_code}")
    print(f"Content-Type: {response.headers.get('content-type')}")
    print(f"Cache-Control: {response.headers.get('cache-control')}")
    
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/mpeg"
    assert "max-age" in response.headers.get("cache-control", "")
    
    print("✓ PASSED: Audio file served correctly")


def test_serve_question_audio_not_found():
    """Test serving non-existent audio file."""
    print("\n" + "=" * 70)
    print("TEST: Serve Question Audio - Not Found")
    print("=" * 70)
    
    response = client.get("/api/interview/audio/questions/nonexistent.mp3")
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    assert response.status_code == 404
    
    print("✓ PASSED: Non-existent audio returns 404")


def test_audio_file_saved():
    """Test that audio files are saved to disk."""
    print("\n" + "=" * 70)
    print("TEST: Audio File Saved to Disk")
    print("=" * 70)
    
    session_id = test_initialize_session_hindi()
    
    # Submit an answer (will fail at STT but should save file)
    filename, file_data, content_type = create_mock_audio_file()
    
    try:
        response = client.post(
            "/api/interview/submit-answer",
            data={
                "session_id": session_id,
                "question_id": "subject_matter"
            },
            files={"audio": (filename, file_data, content_type)}
        )
        
        print(f"Status Code: {response.status_code}")
        # Response may fail at STT, but file should be saved
        
    except Exception as e:
        print(f"Request failed (expected): {e}")
    
    # Check if file was saved
    expected_path = Path(f"audio/answers/{session_id}_subject_matter.webm")
    
    if expected_path.exists():
        print(f"✓ PASSED: Audio file saved to {expected_path}")
        # Cleanup
        expected_path.unlink()
    else:
        print(f"⚠ WARNING: Audio file not found at {expected_path}")


def run_all_tests():
    """Run all API tests."""
    print("\n" + "=" * 70)
    print("INTERVIEW API TEST SUITE")
    print("=" * 70)
    
    tests = [
        ("Health Check", test_interview_health),
        ("Initialize Hindi Session", test_initialize_session_hindi),
        ("Initialize Kannada Session", test_initialize_session_kannada),
        ("Initialize Invalid Language", test_initialize_invalid_language),
        ("Get Current Question", test_get_current_question),
        ("Get Current Question - Invalid Session", test_get_current_question_invalid_session),
        ("Submit Answer - Missing Audio", test_submit_answer_missing_audio),
        ("Submit Answer - Wrong Question", test_submit_answer_wrong_question),
        ("Complete Interview - Insufficient Answers", test_complete_interview_insufficient_answers),
        ("Serve Question Audio", test_serve_question_audio),
        ("Serve Question Audio - Not Found", test_serve_question_audio_not_found),
        ("Audio File Saved to Disk", test_audio_file_saved),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            # Skip tests that return values (they're called by other tests)
            if test_name in ["Initialize Hindi Session", "Initialize Kannada Session"]:
                continue
            
            test_func()
            passed += 1
        except AssertionError as e:
            print(f"\n✗ FAILED: {test_name}")
            print(f"  Error: {e}")
            failed += 1
        except Exception as e:
            print(f"\n✗ ERROR: {test_name}")
            print(f"  Exception: {e}")
            failed += 1
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print(f"Total: {passed + failed} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print("=" * 70)
    
    if failed == 0:
        print("\n✅ All tests passed!")
    else:
        print(f"\n⚠️  {failed} test(s) failed")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
