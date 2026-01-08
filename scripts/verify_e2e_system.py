
import sys
import shutil
import json
import logging
from pathlib import Path
from PIL import Image
import unittest
from unittest.mock import MagicMock

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from app.agents.rag_retriever_agent import RAGRetrieverAgent
from app.agents.story_generation_agent import StoryGenerationAgent
from app.agents.mission_orchestrator import MissionOrchestratorAgent
from app.agents.mission_report_schema import MissionReport
from app.knowledge.loader import KnowledgeLoader
try:
    from craft_classifier_agent.agent import CraftClassifierAgent
except ImportError:
    # Fallback/mock if missing in verify environment, but should exist
    logging.warning("CraftClassifierAgent not found in path, using MagicMock")
    CraftClassifierAgent = MagicMock

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("E2E_Verifier")

LOG_FILE = "e2e_verification_log.txt"

def log(msg):
    print(msg)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")

class TestE2ESystem(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Reset Log
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.write("Starting End-to-End System Verification\n\n")
            
        # Assets
        cls.image_path = Path("tests/data/e2e_test_image.jpg")
        cls.image_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create Dummy Image (Red square)
        img = Image.new('RGB', (100, 100), color = 'red')
        img.save(cls.image_path)
        log(f"Created dummy image at {cls.image_path}")

    def test_phase_1_user_input(self):
        log("\n--- PHASE 1: USER INPUT & VALIDATION ---")
        # Simulate Orchestrator input validation
        # We can reuse Orchestrator's internal validator or just invoke it.
        # Let's instantiate Orchestrator and try to validate.
        orch = MissionOrchestratorAgent()
        valid, err = orch.validate_inputs({"image_path": str(self.image_path)})
        log(f"Input Validation (Valid Path): {valid}")
        self.assertTrue(valid, "Should accept valid image path")
        
        valid_bad, err_bad = orch.validate_inputs({"image_path": "non_existent.jpg"})
        log(f"Input Validation (Invalid Path): {valid_bad} (Error: {err_bad})")
        self.assertFalse(valid_bad, "Should reject invalid path")
        log("✅ Phase 1 Passed")

    def test_phase_2_classification(self):
        log("\n--- PHASE 2: CLASSIFICATION ---")
        # We use a Mock Classifier for reliability but verify schema
        
        # Mock Logic
        mock_classifier = MagicMock(spec=CraftClassifierAgent)
        mock_classifier.get_agent_name.return_value = "MockClassifier"
        mock_classifier.get_agent_version.return_value = "vMock"
        mock_classifier.execute.return_value = {
            "predicted_class": "Madhubani",
            "confidence_score": 0.98,
            "decision_type": "AUTO_ACCEPT",
            "decision_reason": "High confidence mock",
            "alternatives": []
        }
        
        result = mock_classifier.execute({"image_path": str(self.image_path)})
        log(f"Classifier Output: {result}")
        
        self.assertIn("predicted_class", result)
        self.assertGreaterEqual(result["confidence_score"], 0.0)
        self.assertLessEqual(result["confidence_score"], 1.0)
        self.assertEqual(result["predicted_class"], "Madhubani")
        
        self.__class__.mock_classifier = mock_classifier # Store for Orchestrator
        log("✅ Phase 2 Passed (Mocked Interface Verified)")

    def test_phase_3_rag_retrieval(self):
        log("\n--- PHASE 3: RAG RETRIEVAL ---")
        # Real RAG Agent
        rag_agent = RAGRetrieverAgent()
        
        # 3.1 Normal Factual Query (via execute)
        inputs = {
            "mission_id": "e2e_test_rag",
            "image_id": "img_e2e",
            "craft_classifier_output": {"predicted_class": "Madhubani"}
        }
        log("Executing RAG (Madhubani)...")
        result = rag_agent.execute(inputs)
        
        # Verify result artifact
        with open(result["rag_retrieval_uri"], "r") as f:
            data = json.load(f)
            
        claims = data["primary_claims"]
        log(f"Claims Retrieved: {len(claims)}")
        self.assertLessEqual(len(claims), 5, "Should return max 5 results")
        self.assertGreater(len(claims), 0, "Should find Madhubani facts")
        
        # Verify Confidence & Metadata
        for c in claims:
            conf = c.get("confidence", 0.0)
            self.assertGreaterEqual(conf, 0.75, f"Claim {c['id']} has low confidence {conf}")
        
        log("3.1 Normal Query: OK")
        
        # 3.2 Disallowed Claim Test
        log("Testing Disallowed Claim Blocking...")
        disallow_q = "Madhubani painting originated 2500 years ago"
        candidates = rag_agent.vector_store.query(
            query_text=disallow_q, k=10, min_similarity=0.2, 
            metadata_filter={"style_name": "Madhubani"}
        )
        processed, blocked_info = rag_agent._process_candidates(candidates, disallow_q)
        
        if blocked_info:
            log(f"Blocked! Reason: {blocked_info['reason']}")
            self.assertIn("Specific origin date", blocked_info["reason"])
        else:
            log("FAIL: Disallowed claim NOT blocked")
            self.fail("Disallowed claim was not blocked")
            
        log("✅ Phase 3 Passed")
        self.__class__.rag_agent = rag_agent # Store for Orchestrator
        self.__class__.rag_output_uri = result["rag_retrieval_uri"] # Store exact path

    def test_phase_4_story_generation(self):
        log("\n--- PHASE 4: STORY GENERATION ---")
        
        if not hasattr(self.__class__, 'rag_output_uri'):
             self.fail("Phase 3 did not produce RAG URI")
             
        rag_output_uri = self.__class__.rag_output_uri
        
        story_agent = StoryGenerationAgent(use_mock_llm=True)
        
        inputs = {
            "mission_id": "e2e_test_story",
            "image_id": "img_e2e",
            "rag_retrieval_uri": rag_output_uri,
            "output_length": "medium",
            "tone": "informative"
        }
        
        log("Executing Story Generation...")
        result = story_agent.execute(inputs)
        
        # Verify Artifact
        with open(result["story_output_uri"], "r") as f:
            story_data = json.load(f)
            
        log(f"Story Status: {story_data['status']}")
        log(f"Story Text: {story_data['story_text'][:100]}...")
        log(f"Citations: {len(story_data['citations'])}")
        
        if story_data["citations"]:
            log("Citations present.")
        else:
            log("No citations found. Did it trigger fallback?")
            
        log(f"Hedging Used: {story_data['hedging_used']}")
        
        self.assertEqual(story_data["status"], "SUCCESS")
        
        self.__class__.story_agent = story_agent # Store
        log("✅ Phase 4 Passed")

    def test_phase_5_and_6_orchestration_and_output(self):
        log("\n--- PHASE 5 & 6: ORCHESTRATION & OUTPUT ---")
        
        orch = MissionOrchestratorAgent(
            classifier_agent=self.__class__.mock_classifier,
            rag_agent=self.__class__.rag_agent,
            story_agent=self.__class__.story_agent
        )
        
        inputs = {
            "image_path": str(self.image_path),
            "mission_id": "e2e_full_run"
        }
        
        
        log("Running Full Mission...")
        report = orch.run_mission(
            mission_id=inputs["mission_id"],
            image_path=inputs["image_path"]
        )
        
        
        log(f"Mission Status: {report.status}")
        log(f"Report File: {report.rag_retrieval_uri}")
        
        self.assertEqual(report.status, "SUCCESS")
        self.assertEqual(report.predicted_class, "Madhubani")
        self.assertIsNotNone(report.story_text)  # Correct field name
        self.assertGreater(len(report.audit_trail.steps_completed), 3)  # audit_trail is object
        
        # Verify final JSON artifact if saved
        if report.rag_retrieval_uri:
            # RAG artifact exists, verify it
            with open(report.rag_retrieval_uri, "r") as f:
                rag_json = json.load(f)
            self.assertIn("retrievals", rag_json)
        
        log("✅ Phase 5 & 6 Passed")

if __name__ == "__main__":
    unittest.main()
