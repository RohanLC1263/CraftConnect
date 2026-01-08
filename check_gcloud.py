# check_gcloud.py
"""
Comprehensive check:
 - Firestore
 - Cloud Storage
 - Vertex AI (list models & endpoints)
 - Cloud Text-to-Speech (write sample.mp3)

Requires:
  pip install google-cloud-firestore google-cloud-storage google-cloud-aiplatform google-cloud-texttospeech
Set:
  GOOGLE_APPLICATION_CREDENTIALS environment var to your service account JSON.
"""

import os
import sys

# --- Basic checks: Firestore + Storage ---
def check_firestore_storage():
    try:
        from google.cloud import firestore, storage
    except Exception as e:
        print("❌ Missing Firestore/Storage libraries:", e)
        return

    try:
        fs = firestore.Client()
        print(f"✅ Firestore client created; project: {fs.project}")
    except Exception as e:
        print("❌ Firestore error:", e)

    try:
        st = storage.Client()
        print(f"✅ Storage client created; project: {st.project}")
    except Exception as e:
        print("❌ Storage error:", e)

# --- Vertex AI check: list models & endpoints ---
def check_vertex(project: str, location: str):
    try:
        from google.cloud import aiplatform
    except Exception as e:
        print("❌ Missing google-cloud-aiplatform library:", e)
        return

    try:
        aiplatform.init(project=project, location=location)
        models = list(aiplatform.Model.list())
        endpoints = list(aiplatform.Endpoint.list())

        print(f"✅ Vertex AI reachable (project={project}, location={location})")
        print(f"  - Models found: {len(models)}")
        for m in models[:10]:
            # resource_name like: projects/.../locations/.../models/...
            print(f"    • {getattr(m, 'resource_name', str(m))}")

        print(f"  - Endpoints found: {len(endpoints)}")
        for e in endpoints[:10]:
            print(f"    • {getattr(e, 'resource_name', str(e))}")

    except Exception as e:
        print("❌ Vertex AI check failed:", e)

# --- Text-to-Speech check: synthesize a sample MP3 ---
def check_tts(output_path="sample.mp3"):
    try:
        from google.cloud import texttospeech
    except Exception as e:
        print("❌ Missing google-cloud-texttospeech library:", e)
        return

    try:
        client = texttospeech.TextToSpeechClient()
        synthesis_input = texttospeech.SynthesisInput(
            text="Hello from CraftConnect. This verifies Text-to-Speech access."
        )
        voice = texttospeech.VoiceSelectionParams(
            language_code="en-US",
            ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL
        )
        audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)

        response = client.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )

        with open(output_path, "wb") as out:
            out.write(response.audio_content)
        print(f"✅ Text-to-Speech succeeded — saved to {output_path}")

    except Exception as e:
        print("❌ Text-to-Speech check failed:", e)

# --- Entrypoint ---
if __name__ == "__main__":
    PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT") or "craftconnect-demo"
    LOCATION = "us-central1"

    print("GOOGLE_APPLICATION_CREDENTIALS =", os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"))
    print()

    check_firestore_storage()
    print()
    check_vertex(PROJECT, LOCATION)
    print()
    check_tts("sample.mp3")
