import json
import pyttsx3
import os
import re

MISSION_ID = "mission_da13952e"
DATA_DIR = "d:/Projects/CraftConnect/data"
MISSION_DIR = os.path.join(DATA_DIR, "missions", MISSION_ID)
REPORT_PATH = os.path.join(MISSION_DIR, "mission_report.json")
AUDIO_PATH = os.path.join(MISSION_DIR, "media", "narration_en.mp3")

def run():
    print(f"Fixing audio for {MISSION_ID}...")
    
    if not os.path.exists(REPORT_PATH):
        print("Report not found!")
        return

    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    story_text = data.get("story_text", "")
    if not story_text:
        print("No story text found.")
        return

    # Clean text
    clean_text = re.sub(r'\[.*?\]', '', story_text) 
    clean_text = re.sub(r'#+\s', '', clean_text)
    clean_text = re.sub(r'\*\*', '', clean_text)
    
    print(f"Generating audio for text (len={len(clean_text)})...")
    
    try:
        engine = pyttsx3.init()
        # engine.setProperty('rate', 150)
        os.makedirs(os.path.dirname(AUDIO_PATH), exist_ok=True)
        engine.save_to_file(clean_text, AUDIO_PATH)
        engine.runAndWait()
        print(f"Success! Audio saved to {AUDIO_PATH}")
        print(f"File size: {os.path.getsize(AUDIO_PATH)} bytes")
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    run()
