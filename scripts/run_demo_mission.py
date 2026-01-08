import sys
import os
from pathlib import Path

# Add project root to path
sys.path.append(os.getcwd())

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

from app.agents.mission_orchestrator import MissionOrchestratorAgent

def run_demo():
    print("Initializing Agent with LLM Router...")
    print("Fallback chain: Gemini -> Groq -> Ollama -> Mock")
    
    # No need to pass llm_base_url or use_mock_llm anymore
    # LLM Router handles everything automatically
    agent = MissionOrchestratorAgent()
    
    image_path = "paintings_v1/active/MADHUBANI/madhubani0.jpg"
    print(f"\nRunning mission on {image_path}...")
    
    report = agent.run_mission(
        mission_id="demo_user_request", 
        image_path=image_path
    )
    
    print("\n" + "=" * 60)
    print("MISSION REPORT")
    print("=" * 60)
    print(f"Mission ID: {report.mission_id}")
    print(f"Status: {report.status}")
    print(f"Classification: {report.predicted_class} (confidence: {report.confidence_score:.2f})")
    
    # Display LLM Backend Transparency
    print("\n" + "-" * 60)
    print("LLM BACKEND TRANSPARENCY")
    print("-" * 60)
    print(f"Backend Used: {report.llm_backend_used or 'N/A'}")
    print(f"Fallback Reason: {report.llm_fallback_reason or 'none'}")
    print(f"Demo Mode (deprecated): {report.demo_mode}")

    if (report.llm_backend_used or "").lower() == "mock":
        print("\n" + "!" * 60)
        print("WARNING: Running in MOCK LLM mode (test-only fallback)")
        print("- No successful real LLM response was obtained")
        print(f"- Fallback reason: {report.llm_fallback_reason or 'unknown'}")
        print("- Configure GEMINI_API_KEY and/or GROQ_API_KEY in .env for real LLM happy path")
        print("!" * 60)
    
    print("\n" + "-" * 60)
    print("GENERATED STORY")
    print("-" * 60)
    print(report.story_text)
    print("-" * 60)

    # Marketplace Readiness
    if report.marketplace_report:
        mr = report.marketplace_report
        print("\n" + "-" * 60)
        print("MARKETPLACE READINESS")
        print("-" * 60)
        print(f"Eligibility: {mr.get('eligibility_summary', {}).get('status', 'N/A')}")
        print(f"Readiness Level: {mr.get('readiness_level', 'N/A')}")
        print("Next Steps:")
        for step in mr.get('suggested_next_steps', []):
            print(f"- {step}")

    # Check for artifacts
    mission_dir = Path(f"data/missions/{report.mission_id}")
    packager_dir = mission_dir / "packager"
    
    print("\n" + "-" * 60)
    print("ARTIFACTS")
    print("-" * 60)
    if packager_dir.exists():
        print(f"[OK] Packager artifacts found:")
        for f in packager_dir.glob("*"):
            print(f"  - {f.name}")
    else:
        print("[X] Packager artifacts not found")
    
    print("=" * 60)

if __name__ == "__main__":
    run_demo()
