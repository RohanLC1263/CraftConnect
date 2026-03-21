"""
Manual API Testing Guide
Example cURL commands and Postman collection for testing interview endpoints.
"""

# ========================================
# EXAMPLE cURL COMMANDS
# ========================================

## Prerequisites
# 1. Backend server running: uvicorn app.main:app --reload
# 2. Audio files generated in audio/questions/
# 3. Database initialized with interview tables

## Test Workflow

### Step 1: Health Check
curl -X GET http://localhost:8000/api/interview/health

# Expected Response:
# {
#   "status": "healthy",
#   "agent_initialized": true,
#   "question_audio_dir_exists": true,
#   "answer_audio_dir_exists": true,
#   "confidence_threshold": 0.7,
#   "total_questions": 5
# }


### Step 2: Initialize Hindi Session
curl -X POST http://localhost:8000/api/interview/initialize \
  -F "language=hi" \
  -F "artisan_id=test_artisan_123"

# Expected Response (201 Created):
# {
#   "session_id": "interview_abc123...",
#   "language": "hi",
#   "total_questions": 5,
#   "current_question": {
#     "index": 0,
#     "id": "subject_matter",
#     "text_native": "इस पेंटिंग में क्या दिखाया गया है?...",
#     "text_english": "What is depicted in this painting?...",
#     "audio_url": "/audio/questions/hi_subject_matter.mp3",
#     "category": "content"
#   }
# }

# SAVE THE session_id FOR NEXT STEPS!


### Step 3: Initialize Kannada Session
curl -X POST http://localhost:8000/api/interview/initialize \
  -F "language=kn"

# Expected Response (201 Created):
# Similar to above but with language="kn" and Kannada text


### Step 4: Get Current Question (Resume Capability)
# Replace {session_id} with actual session ID from Step 2
curl -X GET http://localhost:8000/api/interview/current/{session_id}

# Expected Response (200 OK):
# {
#   "session_id": "interview_abc123",
#   "status": "in_progress",
#   "progress": {
#     "current": 0,
#     "total": 5,
#     "answered": 0
#   },
#   "current_question": {
#     "index": 0,
#     "id": "subject_matter",
#     ...
#   }
# }


### Step 5: Submit Answer (BLOCKING - will take 5-10 seconds)
# You need an actual audio file for this test
# Create a test audio file: test_audio.webm

curl -X POST http://localhost:8000/api/interview/submit-answer \
  -F "session_id={session_id}" \
  -F "question_id=subject_matter" \
  -F "audio=@test_audio.webm"

# Expected Response - Success (200 OK):
# {
#   "status": "success",
#   "transcription": {
#     "native": "यह राधा को मानसून में दिखाता है",
#     "confidence": 0.92
#   },
#   "translation": {
#     "english": "This shows Radha in the monsoon"
#   },
#   "next_question": {
#     "index": 1,
#     "id": "special_technique",
#     ...
#   }
# }

# Expected Response - Retry Required (200 OK):
# {
#   "status": "retry_required",
#   "error": "low_confidence",
#   "message": "We couldn't hear you clearly (confidence: 45%). Please try again.",
#   "confidence": 0.45,
#   "transcription": "unclear audio"
# }


### Step 6: Complete Interview (After 3+ Answers)
curl -X POST http://localhost:8000/api/interview/complete \
  -F "session_id={session_id}"

# Expected Response - Success (200 OK):
# {
#   "status": "completed",
#   "session_id": "interview_abc123",
#   "answers_count": 5,
#   "customization_data": {
#     "subject_matter": {
#       "native": "...",
#       "english": "...",
#       "confidence": 0.92,
#       "category": "content"
#     },
#     ...
#   },
#   "completed_at": "2026-02-07T22:30:00Z"
# }

# Expected Response - Insufficient Answers (400 Bad Request):
# {
#   "detail": {
#     "error": "insufficient_answers",
#     "message": "Insufficient answers: 2 < 3 required"
#   }
# }


### Step 7: Get Question Audio
curl -X GET http://localhost:8000/api/interview/audio/questions/hi_subject_matter.mp3 \
  --output subject_matter.mp3

# Expected Response (200 OK):
# Audio file downloaded
# Headers:
#   Content-Type: audio/mpeg
#   Cache-Control: public, max-age=86400


# ========================================
# ERROR SCENARIOS
# ========================================

### Invalid Language
curl -X POST http://localhost:8000/api/interview/initialize \
  -F "language=en"

# Expected: 400 Bad Request
# {
#   "detail": {
#     "error": "validation_error",
#     "message": "Invalid language: en. Must be 'hi' or 'kn'"
#   }
# }


### Invalid Session ID
curl -X GET http://localhost:8000/api/interview/current/invalid_session

# Expected: 404 Not Found
# {
#   "detail": {
#     "error": "session_not_found",
#     "message": "Session not found: invalid_session"
#   }
# }


### Wrong Question Order
curl -X POST http://localhost:8000/api/interview/submit-answer \
  -F "session_id={session_id}" \
  -F "question_id=special_technique" \
  -F "audio=@test_audio.webm"

# Expected: 400 Bad Request (if on question 0)
# {
#   "detail": {
#     "error": "invalid_question",
#     "message": "Question mismatch. Expected subject_matter, got special_technique"
#   }
# }


### Missing Audio File
curl -X POST http://localhost:8000/api/interview/submit-answer \
  -F "session_id={session_id}" \
  -F "question_id=subject_matter"

# Expected: 422 Unprocessable Entity


# ========================================
# POSTMAN COLLECTION (JSON)
# ========================================

"""
{
  "info": {
    "name": "CraftConnect Interview API",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "item": [
    {
      "name": "Health Check",
      "request": {
        "method": "GET",
        "header": [],
        "url": {
          "raw": "http://localhost:8000/api/interview/health",
          "protocol": "http",
          "host": ["localhost"],
          "port": "8000",
          "path": ["api", "interview", "health"]
        }
      }
    },
    {
      "name": "Initialize Session (Hindi)",
      "request": {
        "method": "POST",
        "header": [],
        "body": {
          "mode": "formdata",
          "formdata": [
            {"key": "language", "value": "hi", "type": "text"},
            {"key": "artisan_id", "value": "test_artisan_123", "type": "text"}
          ]
        },
        "url": {
          "raw": "http://localhost:8000/api/interview/initialize",
          "protocol": "http",
          "host": ["localhost"],
          "port": "8000",
          "path": ["api", "interview", "initialize"]
        }
      }
    },
    {
      "name": "Get Current Question",
      "request": {
        "method": "GET",
        "header": [],
        "url": {
          "raw": "http://localhost:8000/api/interview/current/{{session_id}}",
          "protocol": "http",
          "host": ["localhost"],
          "port": "8000",
          "path": ["api", "interview", "current", "{{session_id}}"]
        }
      }
    },
    {
      "name": "Submit Answer",
      "request": {
        "method": "POST",
        "header": [],
        "body": {
          "mode": "formdata",
          "formdata": [
            {"key": "session_id", "value": "{{session_id}}", "type": "text"},
            {"key": "question_id", "value": "subject_matter", "type": "text"},
            {"key": "audio", "type": "file", "src": "/path/to/test_audio.webm"}
          ]
        },
        "url": {
          "raw": "http://localhost:8000/api/interview/initialize",
          "protocol": "http",
          "host": ["localhost"],
          "port": "8000",
          "path": ["api", "interview", "submit-answer"]
        }
      }
    },
    {
      "name": "Complete Interview",
      "request": {
        "method": "POST",
        "header": [],
        "body": {
          "mode": "formdata",
          "formdata": [
            {"key": "session_id", "value": "{{session_id}}", "type": "text"}
          ]
        },
        "url": {
          "raw": "http://localhost:8000/api/interview/complete",
          "protocol": "http",
          "host": ["localhost"],
          "port": "8000",
          "path": ["api", "interview", "complete"]
        }
      }
    },
    {
      "name": "Get Question Audio",
      "request": {
        "method": "GET",
        "header": [],
        "url": {
          "raw": "http://localhost:8000/api/interview/audio/questions/hi_subject_matter.mp3",
          "protocol": "http",
          "host": ["localhost"],
          "port": "8000",
          "path": ["api", "interview", "audio", "questions", "hi_subject_matter.mp3"]
        }
      }
    }
  ]
}
"""


# ========================================
# VERIFICATION CHECKLIST
# ========================================

"""
After running the commands above, verify:

✓ Health check returns status "healthy"
✓ Initialize creates session with unique ID
✓ Session ID starts with "interview_"
✓ First question is always "subject_matter" (index 0)
✓ Audio URL points to correct file
✓ Get current question returns progress data
✓ Submit answer is BLOCKING (takes 5-10 seconds)
✓ Audio file is saved to audio/answers/{session_id}_{question_id}.webm
✓ Low confidence triggers retry response
✓ High confidence returns next question
✓ Cannot skip questions (sequential enforcement)
✓ Complete interview requires 3+ answers
✓ Complete interview returns customization_data
✓ Question audio files are served with caching headers
✓ Error responses follow standardized format
✓ All status codes are appropriate (201, 200, 400, 404, 422, 500)
"""


# ========================================
# BROWSER TESTING
# ========================================

"""
To test in browser:

1. Navigate to: http://localhost:8000/docs
   - FastAPI auto-generated documentation
   - Interactive API testing interface

2. Try each endpoint:
   - Click "Try it out"
   - Fill in parameters
   - Execute request
   - View response

3. Check response schemas match Pydantic models

4. Verify error handling with invalid inputs
"""


# ========================================
# PERFORMANCE TESTING
# ========================================

"""
Expected Response Times:

- Health Check: < 50ms
- Initialize Session: < 200ms (database insert)
- Get Current Question: < 100ms (database read)
- Submit Answer: 5-10 seconds (BLOCKING - STT + Translation)
  - STT: 2-3 seconds
  - Translation: 1-2 seconds
  - Database: < 100ms
- Complete Interview: < 500ms (database operations)
- Serve Audio: < 100ms (static file)

Note: Submit Answer is intentionally slow due to AI processing.
Frontend should show loading spinner during this time.
"""
