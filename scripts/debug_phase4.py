
import sys
import json
import logging
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from app.agents.story_generation_agent import StoryGenerationAgent
from app.agents.mission_orchestrator import MissionOrchestratorAgent

logging.basicConfig(level=logging.INFO)

def debug_phase4():
    print("Debugging Phase 4...")
    
    # Locate artifact
    # E2E script used mission_id="e2e_test_rag"
    base_dir = Path("data/missions/e2e_test_rag/artifacts")
    rag_uri = base_dir / "rag_retrieval.json"
    
    if not rag_uri.exists():
        # Try finding anywhere
        search = list(Path("data/missions").glob("**/rag_retrieval.json"))
        if not search:
            print("ERROR: No RAG artifact found")
            return
        # Use latest
        search.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        rag_uri = search[0]
        print(f"Using artifact: {rag_uri}")
    else:
        print(f"Using artifact: {rag_uri}")
        
    story_agent = StoryGenerationAgent(use_mock_llm=True)
    
    inputs = {
        "mission_id": "debug_phase4",
        "image_id": "img_debug",
        "rag_retrieval_uri": str(rag_uri),
        "output_length": "medium",
        "tone": "informative"
    }
    
    with open("debug_p4_log.txt", "w", encoding="utf-8") as logs:
        try:
            # Load and Print JSON first
            if rag_uri.exists():
                with open(rag_uri, "r") as f:
                    data = json.load(f)
                logs.write("--- JSON ARTIFACT CONTENT ---\n")
                logs.write(json.dumps(data, indent=2))
                logs.write("\n-----------------------------\n")
                
                # Manual Schema Validation Check attempt
                from app.agents.schemas import RAGRetrieval
                try:
                    RAGRetrieval(**data)
                    logs.write("Manual Validation: PASS\n")
                except Exception as e:
                    logs.write(f"Manual Validation: FAIL - {e}\n")

            logs.write("Executing Agent...\n")
            result = story_agent.execute(inputs)
            logs.write("Success!\n")
            logs.write(json.dumps(result, indent=2))
            
        except Exception as e:
            logs.write(f"FAIL: {e}\n")
            import traceback
            traceback.print_exc(file=logs)
        
        # Also try via Orchestrator to see if instantiation fails
        # orch = MissionOrchestratorAgent(story_agent=story_agent)
        # print("Orchestrator init ok")
        
        
if __name__ == "__main__":
    debug_phase4()
