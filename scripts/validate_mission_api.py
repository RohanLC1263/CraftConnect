import requests
import time
import sys
import os
import json

BASE_URL = "http://127.0.0.1:8000"

def run_test(image_path):
    print(f"Testing with image: {image_path}")
    
    # 1. Trigger Mission
    url = f"{BASE_URL}/api/mission"
    files = {'file': open(image_path, 'rb')}
    try:
        response = requests.post(url, files=files)
        response.raise_for_status()
        data = response.json()
        mission_id = data.get("mission_id")
        print(f"Mission started. ID: {mission_id}")
    except Exception as e:
        print(f"Failed to start mission: {e}")
        sys.exit(1)

    # 2. Poll Status
    status = "PENDING"
    while status not in ["SUCCESS", "PARTIAL", "FAILED", "CURATED_CATALOG"]:
        time.sleep(2)
        try:
            r = requests.get(f"{BASE_URL}/api/mission/{mission_id}/status")
            r.raise_for_status()
            status_data = r.json()
            # Backend may return "global_status" in /status endpoint
            status = status_data.get("global_status", status_data.get("status"))
            print(f"Current Status: {status}")
        except Exception as e:
            print(f"Error polling status: {e}")
            break

    print(f"Final Status: {status}")

    # 3. Verify Report artifact locally
    # We expect mission_report.json as the single source of truth
    audit_path = os.path.join(os.getcwd(), "data", "missions", mission_id, "mission_report.json")
    print(f"Checking for report file at: {audit_path}")
    
    if os.path.exists(audit_path):
        print("PASS: Mission report file exists.")
        try:
            with open(audit_path, 'r') as f:
                content = json.load(f)
                print("Report content valid JSON.")
        except Exception as e:
             print(f"FAIL: Report file exists but is invalid: {e}")
    else:
        print("FAIL: Report file does NOT exist.")

    return mission_id

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python validate_mission_api.py <image_path>")
        sys.exit(1)
    
    run_test(sys.argv[1])
