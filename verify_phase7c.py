
import sys
import os
import time
import logging
from fastapi.testclient import TestClient

# Fix path
sys.path.append(os.getcwd())

from app.main import app
from app.config import global_state
from app.agents.telemetry import get_telemetry_tracker

def verify_telemetry():
    print("--- Verifying Telemetry ---")
    tracker = get_telemetry_tracker()
    tracker.track_agent_run(
        mission_id="test_mission",
        agent_name="TestAgent",
        tokens_input=10,
        tokens_output=20,
        status="SUCCESS"
    )
    
    # Check if file exists
    log_dir = os.path.join("data", "telemetry")
    log_file = os.path.join(log_dir, "telemetry_events.jsonl")
    
    if os.path.exists(log_file):
        print(f"✅ Telemetry log file exists: {log_file}")
        with open(log_file, "r") as f:
            lines = f.readlines()
            print(f"✅ Log content lines: {len(lines)}")
            print(f"✅ Last line: {lines[-1].strip()}")
    else:
        # Might be rotated or not created yet?
        # Check defaults
        print(f"❌ Telemetry log file MISSING at {log_file}")

def verify_orchestrator_init():
    print("\n--- Verifying Orchestrator Init ---")
    if global_state.orchestrator:
        print(f"✅ Orchestrator initialized in GlobalState")
        # Check dependencies
        orch = global_state.orchestrator
        if orch.classifier_agent:
            print("✅ Classifier Agent injected")
        else:
            print("❌ Classifier Agent MISSING")
            
        if orch.rag_agent:
            print("✅ RAG Agent injected")
        else:
            print("❌ RAG Agent MISSING")
    else:
        print("❌ Orchestrator NOT initialized in GlobalState")

def verify_health_endpoint():
    print("\n--- Verifying Health Endpoint ---")
    client = TestClient(app)
    try:
        response = client.get("/api/health")
        if response.status_code == 200:
            print(f"✅ Health Check 200 OK: {response.json()}")
        else:
            print(f"❌ Health Check Failed: {response.status_code} {response.text}")
    except Exception as e:
        print(f"❌ Health Check Exception: {e}")

if __name__ == "__main__":
    # Ensure startup event is run (TestClient usually does this but let's be sure)
    with TestClient(app) as client:
        verify_telemetry()
        verify_orchestrator_init()
        verify_health_endpoint()
