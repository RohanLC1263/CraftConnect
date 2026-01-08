import sys
import json
import logging
from pathlib import Path
from PIL import Image
from unittest.mock import MagicMock

sys.path.append(str(Path(__file__).parent.parent))

from app.agents.mission_orchestrator import MissionOrchestratorAgent
from app.agents.rag_retriever_agent import RAGRetrieverAgent
from app.agents.story_generation_agent import StoryGenerationAgent

logging.basicConfig(level=logging.INFO)

def debug_phase5():
    print("Debugging Phase 5...")
    
    # Create dummy image
    image_path = Path("tests/data/debug_p5_image.jpg")
    image_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new('RGB', (100, 100), color='red')
    img.save(image_path)
    
    # Mock classifier
    mock_classifier = MagicMock()
    mock_classifier.get_agent_name.return_value = "MockClassifier"
    mock_classifier.get_agent_version.return_value = "vMock"
    mock_classifier.classify.return_value = MagicMock(
        predicted_class=MagicMock(value="MADHUBANI"),
        confidence_score=0.98,
        top_k_alternatives={},
        decision_type=MagicMock(value="AUTO_ACCEPT"),
        decision_reason="Mocked classification"
    )
    
    # Real agents
    rag_agent = RAGRetrieverAgent()
    story_agent = StoryGenerationAgent(use_mock_llm=True)
    
    # Orchestrator
    orch = MissionOrchestratorAgent(
        classifier_agent=mock_classifier,
        rag_agent=rag_agent,
        story_agent=story_agent
    )
    
    print("Running mission...")
    try:
        report = orch.run_mission(
            mission_id="debug_p5",
            image_path=str(image_path)
        )
        print(f"SUCCESS! Status: {report.status}")
        print(f"Predicted Class: {report.predicted_class}")
        print(f"Story Text: {report.story_text[:100] if report.story_text else 'None'}...")
        print(f"Audit Steps: {len(report.audit_trail.steps_completed)}")
        
    except Exception as e:
        print(f"FAIL: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_phase5()
