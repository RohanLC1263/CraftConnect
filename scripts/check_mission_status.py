import requests
import json
import os
import sys

BASE_URL = "http://127.0.0.1:8000"
MISSION_ID = "mission_8eac6869"

def check_status():
    print(f"Checking status for {MISSION_ID}")
    try:
        r = requests.get(f"{BASE_URL}/api/mission/{MISSION_ID}/status")
        r.raise_for_status()
        data = r.json()
        print(f"Full Response: {json.dumps(data, indent=2)}")
        status = data.get("global_status")
        print(f"Global Status: {status}")
    except Exception as e:
        print(f"Error checking status: {e}")

    audit_path = os.path.join(os.getcwd(), "data", "missions", MISSION_ID, "mission_audit_trail.json")
    if os.path.exists(audit_path):
        print(f"PASS: Audit trail exists at {audit_path}")
        with open(audit_path, 'r') as f:
            print(f"Content: {f.read()[:500]}...") # Print beginning
    else:
        print(f"FAIL: Audit trail does NOT exist at {audit_path}")

if __name__ == "__main__":
    check_status()
