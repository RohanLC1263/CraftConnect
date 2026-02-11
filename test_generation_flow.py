
import sys
import os
import json
from pathlib import Path
from unittest.mock import MagicMock

# Add app to path
sys.path.append(os.getcwd())

from app.agents.mission_orchestrator import MissionOrchestratorAgent
from app.agents.listing_content_assistant import ListingContentAssistant

def test_direct_logic():
    print("Testing generate_listing_from_interview logic directly...")
    
    # 1. Setup Data Dir
    DATA_DIR = "data"
    MISSION_ID = "test_mission_logic_v1"
    
    mission_dir = Path(f"{DATA_DIR}/missions/{MISSION_ID}")
    mission_dir.mkdir(parents=True, exist_ok=True)
    
    # 2. Mock Mission Report
    report_data = {
        "mission_id": MISSION_ID,
        "rag_retrieval_uri": str(mission_dir / "artifacts/rag_retrieval.json"),
        "story_text": "Story about craft.",
        "predicted_class": "Pichwai"
    }
    with open(mission_dir / "mission_report.json", "w") as f:
        json.dump(report_data, f)
        
    # 3. Mock RAG Artifact (Required by Logic)
    (mission_dir / "artifacts").mkdir(exist_ok=True)
    with open(mission_dir / "artifacts/rag_retrieval.json", "w") as f:
        json.dump({}, f)

    # 4. Mock Interview Data
    interview_data = {
        "answers": [
            {"question_index": 1, "question_text": "Q1", "answer_text": "Answer One"},
            {"question_index": 2, "question_text": "Q2", "answer_text": "Answer Two"}
        ]
    }
    
    # 5. Initialize Orchestrator with Mocks
    # We only need listing_assistant to work
    mock_listing = MagicMock()
    
    # We need a real-ish return from generate_draft to ensure save works
    from app.schemas.listing_content import ListingContentDraft, ListingField
    
    # Create valid dummy draft object
    dummy_field = ListingField(id="test", display_name="Test", content="Test Content", source="ai_generated", rationale="test", non_ai_field=False)
    dummy_draft = ListingContentDraft(
        title=dummy_field,
        short_description=dummy_field,
        description=dummy_field,
        bullet_points=[dummy_field],
        tags=["test"],
        materials=dummy_field,
        care_instructions=dummy_field,
        artisan_attribution=dummy_field,
        marketplace_hints={},
        decision_trace={}
    )
    
    mock_listing.generate_draft.return_value = dummy_draft
    
    # Mock other agents to None or MagicMock
    orchestrator = MissionOrchestratorAgent(
        classifier_agent=MagicMock(),
        rag_agent=MagicMock(),
        story_agent=MagicMock(),
        packager_agent=MagicMock(),
        auth_validator_agent=MagicMock(),
        listing_assistant=mock_listing,
        # others optional
    )
    
    # 6. Run Method
    try:
        result = orchestrator.generate_listing_from_interview(MISSION_ID, interview_data)
        print("Method executed successfully.")
        
        # 7. Verification
        # Check if generate_draft was called with interview_context
        args, kwargs = mock_listing.generate_draft.call_args
        context = kwargs.get('interview_context')
        print(f"Captured Context:\n{context}")
        
        if "Answer One" in context and "Answer Two" in context:
            print("SUCCESS: Context contains interview answers.")
        else:
            print("FAILURE: Context missing answers.")
            
        # Check if file saved
        if (mission_dir / "listing/draft.json").exists():
             print("SUCCESS: Draft file saved.")
        else:
             print("FAILURE: Draft file not saved.")
             
    except Exception as e:
        print(f"Execution Failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_direct_logic()
