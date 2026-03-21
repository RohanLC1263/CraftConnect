import asyncio
import logging
import json
import os
import shutil
from pathlib import Path
from unittest.mock import MagicMock

from app.agents.mission_orchestrator import MissionOrchestratorAgent, MissionInput
from app.agents.orchestrator.agent_container import AgentContainer
from tests.stress_tests.mocks import MockLLMRouter, MockSupabase

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("StressTest")

# Mock Data
MOCK_VISION_OUTPUT = {
    "predictions": [{"label": "Madhubani", "confidence": 0.95}],
    "predicted_class": "Madhubani",
    "materials": ["paper", "natural_dyes"],
    "dimensions": {"height": 10, "width": 10}
}
MOCK_RAG_RETRIEVAL = {
    "retrievals": [{"source_id": "MAD-001", "text_snippet": "Madhubani art is from Bihar.", "similarity": 0.9}],
    "retrieval_quality": {"no_matches": False, "blocked_content_detected": False}
}
MOCK_STORY_OUTPUT = {
    "story_text": "In the heart of Bihar... [MAD-001]",
    "citations": ["MAD-001"],
    "title": "The Mithila Legacy"
}
MOCK_TRUST_PROFILE = {
    "trust_score": 90,
    "verification_level": "gold"
}
MOCK_READINESS_REPORT = {
    "readiness_level": "HIGH",
    "checklist": []
}
MOCK_PACKAGER_OUTPUT = {
    "export_bundle_uri": "mock/bundle.zip",
    "platforms_packaged": ["etsy", "instagram"]
}
MOCK_MARKET_SNAPSHOT = {
    "status": "EXPERIMENTAL",
    "confidence": 0.75,
    "price_range": {"min": 1000, "max": 2000}
}

async def run_feature_execution_test():
    """
    Executes a full mission with Mock Components.
    """
    logger.info(">>> STARTING PHASE 1: FULL FEATURE EXECUTION TEST")
    
    # 1. Setup Environment
    base_dir = Path("tests/stress_tests/data")
    if base_dir.exists():
        shutil.rmtree(base_dir)
    base_dir.mkdir(parents=True)
    os.environ["CRAFTCONNECT_DATA_DIR"] = str(base_dir)

    # 2. Setup Mocks
    mock_llm = MockLLMRouter()
    
    # Configure LLM Responses for each Agent
    # Story Generation
    mock_llm.set_response("StoryGenerationAgent", {
        "text": json.dumps(MOCK_STORY_OUTPUT)
    })
    # Listing Assistant
    mock_llm.set_response("ListingContentAssistant", {
        "text": json.dumps({
            "title": "Mithila Masterpiece",
            "short_description": "Beautiful painting.",
            "description_markdown": "# Art\n...",
            "bullet_points": ["Handmade", "Authentic"],
            "tags": ["art", "bihar"]
        })
    })
    # Auth Validator
    mock_llm.set_response("AuthValidatorAgent", {
        "text": json.dumps({"authenticity_score": 95, "flags": []})
    })
    # Conversation (if triggered)
    mock_llm.set_response("ConversationAgent", {
        "text": json.dumps({"translated_text": "Hello"})
    })
    
    # Packager (Social Content)
    mock_llm.set_response("PackagerAgent", {
        "text": "Check out this amazing art! #handmade"
    })

    # 3. Initialize Orchestrator with Mocks
    # We need to inject the MockLLM into the agents.
    # Since AgentContainer instantiates agents internally, we assume 
    # we can monkeypatch or the agents use a singleton/service locator 
    # or we construct the container efficiently.
    
    # In this logic, AgentContainer instantiates agents. 
    # Most agents verify LLMRouter availability or instantiate it.
    # To properly mock, we will monkeypatch app.llm_backends.LLMRouter 
    # or rely on the fact that we can swap instances if AgentContainer allows.
    
    # Let's try monkeypatching module level for the test process
    import app.llm_backends.llm_router
    app.llm_backends.llm_router.LLMRouter = lambda: mock_llm  # Hacky but effective for test script
    
    # Also Mock Vectors Store for RAG
    # We can create a dummy vector store
    mock_vector_store = MagicMock()
    mock_vector_store.query.return_value = [{"text_snippet": "snippet", "metadata": {"chunk_id": "MAD-001"}}]
    
    import app.agents.vector_store
    app.agents.vector_store.get_vector_store = lambda: mock_vector_store
    
    # Instantiate Orchestrator
    orchestrator = MissionOrchestratorAgent(base_dir=base_dir)
    
    # 4. Prepare Input
    # Create a dummy image
    image_path = base_dir / "test_image.jpg"
    image_path.touch()
    
    mission_input = MissionInput(
        mission_id="stress_test_mission_001",
        image_path=str(image_path),
        craft_type="Madhubani" # Hint
    )
    
    # 5. Execute
    logger.info(f"Running Mission {mission_input.mission_id}...")
    try:
        report = await orchestrator.run_mission(mission_input)
        
        # 6. Validate
        logger.info(f"Mission Status: {report.status}")
        logger.info(f"Refinement Steps: {report.refinement_steps_taken}")
        
        assert report.status == "completed", f"Mission failed with stats: {report.status}"
        assert report.generated_artifacts.get("story"), "Missing Story Artifact"
        assert report.generated_artifacts.get("listing"), "Missing Listing Artifact"
        assert report.generated_artifacts.get("trust_profile"), "Missing Trust Profile"
        assert report.generated_artifacts.get("marketplace_readiness"), "Missing Readiness Report"
        assert report.generated_artifacts.get("market_snapshot"), "Missing Market Snapshot"
        assert report.generated_artifacts.get("authenticity_report"), "Missing Authenticity Report"
        
        logger.info("✅ PHASE 1: FULL FEATURE EXECUTION TEST PASSED")
        return True
        
    except Exception as e:
        logger.error(f"❌ PHASE 1 FAILED: {e}", exc_info=True)
        return False

if __name__ == "__main__":
    asyncio.run(run_feature_execution_test())
