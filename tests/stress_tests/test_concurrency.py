import asyncio
import logging
import json
import os
import shutil
from pathlib import Path
from unittest.mock import MagicMock

from app.agents.mission_orchestrator import MissionOrchestratorAgent, MissionInput
from tests.stress_tests.mocks import MockLLMRouter

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("StressTest:Concurrency")

MOCK_STORY = {"story_text": "A shared story", "citations": ["MAD-001"]}
MOCK_LISTING = {"title": "Shared Listing", "tags": []}

async def run_mission_wrapper(orchestrator, mission_id, image_path):
    """Wrapper to run a mission and return result."""
    logger.info(f"STARTING Mission {mission_id}")
    try:
        mission_input = MissionInput(mission_id=mission_id, image_path=str(image_path))
        # Add random small delay to interleave execution
        await asyncio.sleep(0.1) 
        report = await orchestrator.run_mission(mission_input)
        logger.info(f"COMPLETED Mission {mission_id} with status {report.status}")
        return report
    except Exception as e:
        logger.error(f"FAILED Mission {mission_id}: {e}", exc_info=True)
        return None

async def test_concurrency_5x():
    """
    Scenario: 5 Concurrent Missions
    Expectation: All succeed without file lock errors.
    """
    logger.info("\n>>> SCENARIO 3: 5x CONCURRENCY")
    base_dir = Path("tests/stress_tests/data_conc")
    if base_dir.exists(): shutil.rmtree(base_dir)
    base_dir.mkdir(parents=True)
    os.environ["CRAFTCONNECT_DATA_DIR"] = str(base_dir)

    # Setup Mocks
    mock_llm = MockLLMRouter()
    mock_llm.set_response("StoryGenerationAgent", {"text": json.dumps(MOCK_STORY)})
    mock_llm.set_response("ListingContentAssistant", {"text": json.dumps(MOCK_LISTING)})
    # Configure slight latency to ensure overlap
    mock_llm.configure("normal", latency=0.2) 
    
    import app.llm_backends.llm_router
    app.llm_backends.llm_router.LLMRouter = lambda: mock_llm  
    
    # Mock RAG
    mock_vector_store = MagicMock()
    mock_vector_store.query.return_value = [{"text_snippet": "snippet", "metadata": {"chunk_id": "MAD-001"}}]
    import app.agents.vector_store
    app.agents.vector_store.get_vector_store = lambda: mock_vector_store

    orchestrator = MissionOrchestratorAgent(base_dir=base_dir)
    image_path = base_dir / "test.jpg"
    image_path.touch()

    # Launch 5 Missions
    tasks = []
    for i in range(5):
        tasks.append(run_mission_wrapper(orchestrator, f"conc_mission_{i}", image_path))
        
    results = await asyncio.gather(*tasks)
    
    # Validation
    success_count = sum(1 for r in results if r and r.status == "completed")
    logger.info(f"Successful Missions: {success_count}/5")
    
    if success_count == 5:
        logger.info("✅ SCENARIO 3 PASSED: 5/5 Missions completed concurrently.")
        return True
    else:
        logger.error("❌ SCENARIO 3 FAILED: Race condition or error detected.")
        return False

if __name__ == "__main__":
    asyncio.run(test_concurrency_5x())
