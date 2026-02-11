
import os
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.append(os.getcwd())

from app.services.stt_service import STTService

def test_stt():
    print("Initializing STT Service...")
    start_init = time.time()
    stt = STTService()
    print(f"Initialization took {time.time() - start_init:.2f}s")
    
    info = stt.get_backend_info()
    print(f"Backend Info: {info}")
    
    if not info['local_available'] and not info['cloud_available']:
        print("ERROR: No STT backend available!")
        return

    # Create a dummy audio file if none exists (just a text file disguised, might fail actual transcoding but will test path logic)
    # Actually, let's try to find a real file.
    audio_path = "audio/questions/kn_subject_matter.mp3"
    if not os.path.exists(audio_path):
        print(f"Warning: {audio_path} not found. Trying to find any mp3...")
        found = False
        for root, dirs, files in os.walk("audio"):
            for file in files:
                if file.endswith(".mp3") or file.endswith(".wav"):
                    audio_path = os.path.join(root, file)
                    found = True
                    break
            if found: break
    
    if os.path.exists(audio_path):
        print(f"Testing transcription on {audio_path}...")
        start_transcribe = time.time()
        # Note: faster-whisper might fail on non-audio files, but let's see.
        try:
            result = stt.transcribe(audio_path, language="kn")
            print(f"Transcription took {time.time() - start_transcribe:.2f}s")
            print(f"Result: {result}")
        except Exception as e:
            print(f"Transcription failed: {e}")
    else:
        print("No audio file found to test transcription.")

if __name__ == "__main__":
    test_stt()
