import asyncio
import logging
import json
import os
import shutil
from pathlib import Path
from unittest.mock import MagicMock

from app.agents.mission_orchestrator import MissionOrchestratorAgent, MissionInput
from app.agents.orchestrator.agent_container import AgentContainer
from app.utils.error_types import MissionStatus
from tests.stress_tests.mocks import MockLLMRouter

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("StressTest:Failure")

async def test_scenario_timeout():
    """
    Scenario 1: Story Generation Timeout
    Expectation: Mission fails gracefully or marks as partial.
    """
    logger.info("\n>>> SCENARIO 1: LLM TIMEOUT")
    base_dir = Path("tests/stress_tests/data_fail_1")
    if base_dir.exists(): shutil.rmtree(base_dir)
    base_dir.mkdir(parents=True)
    os.environ["CRAFTCONNECT_DATA_DIR"] = str(base_dir)

    # Setup Mocks
    mock_llm = MockLLMRouter()
    # Configure TIMEOUT for everything
    mock_llm.configure("timeout") 
    
    # Init Orchestrator
    import app.llm_backends.llm_router
    app.llm_backends.llm_router.LLMRouter = lambda: mock_llm  
    
    # Mock RAG (Success, to isolate Story Gen failure)
    mock_vector_store = MagicMock()
    mock_vector_store.query.return_value = [{"text_snippet": "snippet", "metadata": {"chunk_id": "MAD-001"}}]
    import app.agents.vector_store
    app.agents.vector_store.get_vector_store = lambda: mock_vector_store

    orchestrator = MissionOrchestratorAgent(base_dir=base_dir)
    image_path = base_dir / "test.jpg"
    image_path.touch()
    
    # Run
    # Override timeout constants for speed
    import app.agents.orchestrator.mission_coordinator
    app.agents.orchestrator.mission_coordinator.TIMEOUT_STORY = 2 # Fast fail
    app.agents.orchestrator.mission_coordinator.TIMEOUT_CLASSIFICATION = 2
    app.agents.orchestrator.mission_coordinator.TIMEOUT_RAG = 2
    
    mission_input = MissionInput(mission_id="fail_timeout", image_path=str(image_path))
    
    try:
        report = await orchestrator.run_mission(mission_input)
        logger.info(f"Report Status: {report.status}")
        
        # Verify it handled it
        if report.status == "failed" or report.status == "partial":
             logger.info("✅ SCENARIO 1 PASSED: System handled timeout gracefully.")
             return True
        else:
             logger.error(f"❌ SCENARIO 1 FAILED: Expected failed/partial, got {report.status}")
             return False
             
    except Exception as e:
        logger.error(f"❌ SCENARIO 1 CRASHED: {e}", exc_info=True)
        return False

async def test_scenario_malformed():
    """
    Scenario 2: Malformed JSON from Listing Agent
    Expectation: Agent catches JSON error and uses fallback.
    """
    logger.info("\n>>> SCENARIO 2: MALFORMED JSON")
    base_dir = Path("tests/stress_tests/data_fail_2")
    if base_dir.exists(): shutil.rmtree(base_dir)
    base_dir.mkdir(parents=True)
    os.environ["CRAFTCONNECT_DATA_DIR"] = str(base_dir)

    # Setup Mocks
    mock_llm = MockLLMRouter()
    mock_llm.configure("malformed") # Everything returns bad JSON
    
    # Monkeypatch
    import app.llm_backends.llm_router
    app.llm_backends.llm_router.LLMRouter = lambda: mock_llm  
    
    orchestrator = MissionOrchestratorAgent(base_dir=base_dir)
    image_path = base_dir / "test.jpg"
    image_path.touch()

    # We need classification to succeed so it gets to Listing Agent
    # We can mock the container's classification result directly? 
    # Or just let MockLLM return valid JSON for classification (if it used LLM)
    # The classifier uses a heuristic or model, let's assume it passes or mocks it.
    # Actually, ClassiferAgent uses Heuristics or Vision Model. 
    # Let's hope the MockLLM 'malformed' doesn't break initialization.
    
    mission_input = MissionInput(mission_id="fail_malformed", image_path=str(image_path))
    
    try:
        report = await orchestrator.run_mission(mission_input)
        logger.info(f"Report Status: {report.status}")
        
        # Check Listing Draft
        # The ListingContentAssistant has a fallback dict in its exception handler!
        # So we expect it to exist, but be generic.
        listing = report.listing_draft
        if listing and listing.get("title", "").startswith("Handcrafted"): 
            logger.info("✅ SCENARIO 2 PASSED: Fallback listing generated despite malformed JSON.")
            return True
        elif report.status == "partial":
             logger.info("✅ SCENARIO 2 PASSED: Mission marked partial.")
             return True
        else:
             logger.error(f"❌ SCENARIO 2 FAILED: Listing missing or status unexpected: {report.status}")
             return False

    except Exception as e:
        logger.error(f"❌ SCENARIO 2 CRASHED: {e}", exc_info=True)
        return False

async def run_failure_tests():
    r1 = await test_scenario_timeout()
    r2 = await test_scenario_malformed()
    if r1 and r2:
        logger.info("\n✅ ALL FAILURE SCENARIOS PASSED")
    else:
        logger.error("\n❌ PRELIMINARY FAILURE TESTS FAILED")

if __name__ == "__main__":
    asyncio.run(run_failure_tests())
