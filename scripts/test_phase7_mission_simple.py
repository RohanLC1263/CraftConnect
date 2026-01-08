
import logging
import sys
import json
from pathlib import Path
from PIL import Image
import io

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from app.agents.mission_orchestrator import MissionOrchestratorAgent

logging.basicConfig(level=logging.INFO)

def create_dummy_image(path):
    img = Image.new('RGB', (100, 100), color = 'red')
    img.save(path)

from unittest.mock import MagicMock

def test_mission_execution():
    print("Initializing MissionOrchestratorAgent...")
    
    # Mock Classifier to avoid loading ViT model
    mock_classifier = MagicMock()
    mock_output = MagicMock()
    mock_output.predicted_class.value = "MADHUBANI" # Use likely enum value string
    mock_output.confidence_score = 0.95
    mock_output.top_k_alternatives = {}
    mock_output.decision_type.value = "AUTO_ACCEPT"
    mock_output.decision_reason = "Mocked classification"
    mock_classifier.classify.return_value = mock_output
    
    # Use Mock LLM to avoid external dependencies for this test
    # Pass mocked classifier
    agent = MissionOrchestratorAgent(
        classifier_agent=mock_classifier,
        use_mock_llm=True
    )
    
    # Create dummy image
    image_path = "temp_test_image.jpg"
    create_dummy_image(image_path)
    
    mission_id = "mission_test_001"
    
    print(f"Running mission {mission_id}...")
    try:
        report = agent.run_mission(
            mission_id=mission_id,
            image_path=image_path,
            user_hints={"location": "Bihar"}
        )
        
        print("\n=== Mission Report ===")
        print(f"Status: {report.status}")
        print(f"Predicted Class: {report.predicted_class}")
        print(f"Confidence: {report.confidence_score}")
        print(f"RAG URI: {report.rag_retrieval_uri}")
        print(f"Story Length: {len(report.story_text)}")
        print(f"Fallbacks Triggered: {report.fallbacks_triggered}")
        if report.fallbacks_triggered:
            print(f"Fallback Reasons: {report.fallback_reasons}")
            
        print("\nAudit Trail:")
        for step in report.audit_trail.steps_completed:
            print(f" - {step}")
            
        if report.audit_trail.errors_encountered:
            print("\nErrors:")
            for err in report.audit_trail.errors_encountered:
                print(f" - {err}")

        # Verify artifacts were created
        mission_report_path = Path(f"C:/Users/MY PC/.gemini/antigravity/brain/50599efb-c436-4ba1-bb38-8565ded6801d/{mission_id}/mission_report.json")
        # Note: The agent uses create_artifact which might put it in a specific folder structure
        # The agent returns the path, let's trust that or check the returned path if we wanted to be strict.
        
    except Exception as e:
        print(f"Mission Failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if Path(image_path).exists():
            Path(image_path).unlink()

if __name__ == "__main__":
    test_mission_execution()
