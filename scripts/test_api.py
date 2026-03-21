import urllib.request
import urllib.parse
import json

def test_api(language):
    url = "http://127.0.0.1:8000/api/interview/initialize"
    data = urllib.parse.urlencode({"language": language}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req) as response:
            res = json.loads(response.read().decode())
            print(f"TEST {language} - Status: {response.status}")
            print(f"Language: {res['language']}")
            print(f"Audio URL: {res['current_question']['audio_url']}")
            print(f"Text: {res['current_question']['text_native']}")
            print("-" * 40)
    except Exception as e:
        print(f"TEST {language} - FAILED: {e}")

if __name__ == "__main__":
    test_api("en")
    test_api("hi")
    test_api("kn")
