
import requests
import os
import json

BASE_URL = "http://127.0.0.1:8000/api/interview"
AUDIO_FILE = "audio/questions/kn_subject_matter.mp3"

def test_interview_flow():
    print("1. Initializing Interview Session...")
    res = requests.post(f"{BASE_URL}/initialize", data={"language": "kn"})
    if res.status_code != 201:
        print(f"Failed to initialize: {res.text}")
        return
    
    data = res.json()
    session_id = data['session_id']
    question_id = data['current_question']['id']
    print(f"Session initialized: {session_id}, Question: {question_id}")
    
    # DEBUG: Use existing session from test_db_write.py
    # session_id = "test_814bf88d" # FROM PREVIOUS OUTPUT
    # question_id = "subject_matter" # Known first question ID
    
    # print(f"Skipping init. Using Session: {session_id}, Question: {question_id}")
    
    print("\n2. Submitting Answer (using dummy audio)...")
    if not os.path.exists(AUDIO_FILE):
        print(f"Audio file not found: {AUDIO_FILE}")
        return

    # Use the sample audio file as the 'answer'
    files = {
        'audio': ('answer.mp3', open(AUDIO_FILE, 'rb'), 'audio/mpeg')
    }
    payload = {
        'session_id': session_id,
        'question_id': question_id
    }
    
    try:
        res = requests.post(f"{BASE_URL}/submit-answer", data=payload, files=files, timeout=30)
        if res.status_code == 200:
            print("Success! Answer processed.")
            print(json.dumps(res.json(), indent=2))
        else:
            print(f"Failed to submit answer: {res.status_code}")
            print(res.text)
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_interview_flow()
