import requests
import time

def test_init():
    url = "http://127.0.0.1:8000/api/interview/initialize"
    data = {'language': 'hi'}
    print(f"POST {url} with {data}...")
    
    start = time.time()
    try:
        resp = requests.post(url, data=data, timeout=10)
        elapsed = time.time() - start
        print(f"Time: {elapsed:.2f}s")
        print(f"Status: {resp.status_code}")
        print(f"Response: {resp.text[:200]}...")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_init()
