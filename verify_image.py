import requests
import os

mission_id = "mission_7191b07a"
url = f"http://127.0.0.1:8000/data/missions/{mission_id}/artifacts/input_image.jpg"

print(f"Testing URL: {url}")

try:
    response = requests.get(url)
    print(f"Status Code: {response.status_code}")
    print(f"Headers: {response.headers}")
    if response.status_code == 200:
        print("Image found! Size:", len(response.content))
    else:
        print("Image NOT found.")
except Exception as e:
    print(f"Connection failed: {e}")
