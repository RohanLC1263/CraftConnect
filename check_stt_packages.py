
try:
    import whisper
    print("openai-whisper: AVAILABLE")
except ImportError:
    print("openai-whisper: NOT AVAILABLE")

try:
    import speech_recognition as sr
    print("SpeechRecognition: AVAILABLE")
except ImportError:
    print("SpeechRecognition: NOT AVAILABLE")
