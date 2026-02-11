
import requests
import time
import os
import sys

BASE_URL = "http://localhost:8000"

def log(msg, status="INFO"):
    colors = {
        "INFO": "\033[94m",
        "PASS": "\033[92m",
        "FAIL": "\033[91m",
        "WARN": "\033[93m",
        "END": "\033[0m"
    }
    print(f"{colors.get(status, '')}[{status}] {msg}{colors['END']}")

def test_list_missions():
    log("Testing GET /api/missions...")
    try:
        res = requests.get(f"{BASE_URL}/api/missions")
        if res.status_code != 200:
            log(f"Status mismatch: {res.status_code}", "FAIL")
            return False
        
        data = res.json()
        if not isinstance(data, list):
            log("Response is not a list", "FAIL")
            return False
            
        log(f"Received {len(data)} missions", "PASS")
        
        if len(data) > 0:
            mission = data[0]
            required_keys = ["mission_id", "created_at", "status", "thumbnail"]
            missing = [k for k in required_keys if k not in mission]
            if missing:
                log(f"Missing keys in mission object: {missing}", "FAIL")
                return False
            log("Mission object schema correct", "PASS")
            
        return True
    except Exception as e:
        log(f"Exception: {e}", "FAIL")
        return False

def test_create_mission():
    log("Testing POST /api/mission...")
    try:
        # Create a dummy image
        with open("test_image.jpg", "wb") as f:
            f.write(b"fake image data")
        with open("test_image.jpg", "rb") as img_file:
            files = {'file': ('test.jpg', img_file, 'image/jpeg')}
            res = requests.post(f"{BASE_URL}/api/mission", files=files)
        
        if res.status_code != 200:
            log(f"Status mismatch: {res.status_code}", "FAIL")
            return None
            
        data = res.json()
        if "mission_id" not in data:
            log("mission_id missing in response", "FAIL")
            return None
            
        mid = data["mission_id"]
        log(f"Created mission: {mid}", "PASS")
        return mid
    except Exception as e:
        log(f"Exception: {e}", "FAIL")
        return None
    finally:
        if os.path.exists("test_image.jpg"):
            os.remove("test_image.jpg")

def test_mission_status(mission_id):
    log(f"Testing GET /api/mission/{mission_id}/status...")
    try:
        res = requests.get(f"{BASE_URL}/api/mission/{mission_id}/status")
        if res.status_code != 200:
            log(f"Status mismatch: {res.status_code}", "FAIL")
            return False
            
        data = res.json()
        required_keys = ["global_status", "agents"]
        missing = [k for k in required_keys if k not in data]
        if missing:
            log(f"Missing keys in status object: {missing}", "FAIL")
            return False
            
        log(f"Status: {data['global_status']}", "PASS")
        log(f"Agents reported: {len(data['agents'])}", "PASS")
        return True
    except Exception as e:
        log(f"Exception: {e}", "FAIL")
        return False

def test_mission_report(mission_id):
    log(f"Testing GET /api/mission/{mission_id}/report...")
    try:
        res = requests.get(f"{BASE_URL}/api/mission/{mission_id}/report")
        if res.status_code != 200:
            log(f"Status mismatch: {res.status_code}", "FAIL")
            return False
            
        data = res.json()
        required_keys = ["vision", "story", "auth", "market", "social", "audio", "bundle", "image", "mission_report"]
        missing = [k for k in required_keys if k not in data]
        if missing:
            log(f"Missing keys in report manifest: {missing}", "FAIL")
            return False
            
        log("Report manifest schema correct", "PASS")
        return True
    except Exception as e:
        log(f"Exception: {e}", "FAIL")
        return False

if __name__ == "__main__":
    log("=== STARTING BACKEND AUDIT ===", "INFO")
    
    # 1. List Missions
    if not test_list_missions():
        sys.exit(1)
        
    # 2. Create Mission
    mission_id = test_create_mission()
    if not mission_id:
        sys.exit(1)
        
    # 3. Check Status (Polling simulation)
    # Wait a bit to let background task start
    time.sleep(2)
    if not test_mission_status(mission_id):
        sys.exit(1)
        
    # 4. Check Report Manifest
    if not test_mission_report(mission_id):
        sys.exit(1)
        
    log("=== AUDIT COMPLETE: ALL PASS ===", "PASS")
