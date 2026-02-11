"""
Simple API Verification Script
Tests that all interview endpoints are accessible.
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint."""
    print("\n" + "=" * 70)
    print("TEST: Health Check")
    print("=" * 70)
    
    try:
        response = requests.get(f"{BASE_URL}/api/interview/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            print("✓ PASSED")
            return True
        else:
            print("✗ FAILED")
            return False
    except Exception as e:
        print(f"✗ ERROR: {e}")
        return False


def test_initialize():
    """Test initialize endpoint."""
    print("\n" + "=" * 70)
    print("TEST: Initialize Session")
    print("=" * 70)
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/interview/initialize",
            data={"language": "hi", "artisan_id": "test_verify"}
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 201:
            data = response.json()
            session_id = data.get("session_id")
            print(f"✓ PASSED - Session: {session_id}")
            return session_id
        else:
            print("✗ FAILED")
            return None
    except Exception as e:
        print(f"✗ ERROR: {e}")
        return None


def test_get_current(session_id):
    """Test get current question endpoint."""
    print("\n" + "=" * 70)
    print("TEST: Get Current Question")
    print("=" * 70)
    
    try:
        response = requests.get(f"{BASE_URL}/api/interview/current/{session_id}")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            print("✓ PASSED")
            return True
        else:
            print("✗ FAILED")
            return False
    except Exception as e:
        print(f"✗ ERROR: {e}")
        return False


def test_audio_serving():
    """Test audio file serving."""
    print("\n" + "=" * 70)
    print("TEST: Serve Question Audio")
    print("=" * 70)
    
    try:
        response = requests.get(
            f"{BASE_URL}/api/interview/audio/questions/hi_subject_matter.mp3"
        )
        print(f"Status: {response.status_code}")
        print(f"Content-Type: {response.headers.get('content-type')}")
        print(f"Content-Length: {response.headers.get('content-length')} bytes")
        print(f"Cache-Control: {response.headers.get('cache-control')}")
        
        if response.status_code == 200:
            print("✓ PASSED")
            return True
        else:
            print("✗ FAILED")
            return False
    except Exception as e:
        print(f"✗ ERROR: {e}")
        return False


def test_docs_available():
    """Test that FastAPI docs are available."""
    print("\n" + "=" * 70)
    print("TEST: FastAPI Documentation")
    print("=" * 70)
    
    try:
        response = requests.get(f"{BASE_URL}/docs")
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✓ PASSED - Docs available at http://localhost:8000/docs")
            return True
        else:
            print("✗ FAILED")
            return False
    except Exception as e:
        print(f"✗ ERROR: {e}")
        return False


def main():
    """Run all verification tests."""
    print("\n" + "=" * 70)
    print("INTERVIEW API VERIFICATION")
    print("=" * 70)
    print("\nTesting endpoints at:", BASE_URL)
    
    results = []
    
    # Test 1: Health
    results.append(("Health Check", test_health()))
    
    # Test 2: Initialize
    session_id = test_initialize()
    results.append(("Initialize Session", session_id is not None))
    
    # Test 3: Get Current (if session created)
    if session_id:
        results.append(("Get Current Question", test_get_current(session_id)))
    
    # Test 4: Audio Serving
    results.append(("Serve Audio", test_audio_serving()))
    
    # Test 5: Docs
    results.append(("FastAPI Docs", test_docs_available()))
    
    # Summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✅ All endpoints verified successfully!")
        print("\nNext steps:")
        print("1. Visit http://localhost:8000/docs to see API documentation")
        print("2. Test submit-answer endpoint with real audio file")
        print("3. Test complete interview workflow")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        print("\nTroubleshooting:")
        print("- Ensure backend server is running: uvicorn app.main:app --reload")
        print("- Check that audio files exist in audio/questions/")
        print("- Verify database is initialized")
    
    print("=" * 70)


if __name__ == "__main__":
    main()
