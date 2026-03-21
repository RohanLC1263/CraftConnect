from fastapi.testclient import TestClient
from app.main import app
import json

client = TestClient(app, raise_server_exceptions=True)

with open("test_results.txt", "w", encoding="utf-8") as f:
    def test_api(language):
        try:
            response = client.post("/api/interview/initialize", data={"language": language})
            res = response.json()
            f.write(f"TEST {language} - Status: {response.status_code}\n")
            if response.status_code in (200, 201):
                f.write(f"Language: {res['language']}\n")
                f.write(f"Audio URL: {res['current_question']['audio_url']}\n")
                f.write(f"Text: {res['current_question']['text_native']}\n")
            else:
                f.write(f"Error: {res}\n")
            f.write("-" * 40 + "\n")
        except Exception as e:
            f.write(f"TEST {language} - FAILED EXCEPTION: {e}\n")
            f.write("-" * 40 + "\n")

    test_api("en")
    test_api("hi")
    test_api("kn")
