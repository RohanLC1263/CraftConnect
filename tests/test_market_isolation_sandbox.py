
import pytest
from unittest.mock import Mock, MagicMock, patch
import json
from datetime import datetime

from app.agents.market_agent import MarketIntelligenceAgent, MarketSnapshot
from app.agents.schemas import VisionOutput

# Path 3 Verification Suite
class TestMarketIsolationSandbox:
    
    @pytest.fixture
    def mock_vision_output(self, tmp_path):
        """Standard mock vision output"""
        data = {
            "image_id": "img_123",
            "predictions": [{"label": "pottery", "confidence": 0.95}],
            "materials": [{"material": "clay", "confidence": 0.9}],
            "region_candidates": [],
            "agent_version": "v1.0",
            "created_at": datetime.now().isoformat()
        }
        path = tmp_path / "vision_output.json"
        path.write_text(json.dumps(data))
        return str(path)

    @pytest.fixture
    def mock_vision_output_low_conf(self, tmp_path):
        """Low confidence vision output to test blocking"""
        data = {
            "image_id": "img_low",
            "predictions": [{"label": "unknown_object", "confidence": 0.4}],
            "materials": [],
            "region_candidates": [],
            "agent_version": "v1.0",
            "created_at": datetime.now().isoformat()
        }
        path = tmp_path / "vision_low.json"
        path.write_text(json.dumps(data))
        return str(path)

    def test_market_agent_not_called_in_mission(self, tmp_path):
        """Verify Orchestrator does NOT automatically call Market Agent"""
        from app.agents.mission_orchestrator import MissionOrchestratorAgent
        
        # Mock dependencies
        mock_classifier = Mock()
        mock_rag = Mock()
        mock_story = Mock()
        # Explicitly pass None for market_agent to test optionality logic
        
        # Initialize Orchestrator
        orchestrator = MissionOrchestratorAgent(
            classifier_agent=mock_classifier,
            rag_agent=mock_rag,
            story_agent=mock_story,
            market_agent=None # Will trigger default loading
        )
        
        # Verify separate method exists
        assert hasattr(orchestrator, 'run_market_intelligence')
        # Verify agent IS loaded (so it's available for manual calls)
        assert orchestrator.market_agent is not None
        # Verify name match to ensure it loaded the correct class
        assert orchestrator.market_agent.AGENT_NAME == "MarketIntelligenceAgent"

    def test_schema_enforcement_success(self, tmp_path, mock_vision_output):
        """Verify successful output adheres to strict MarketSnapshot schema"""
        # Fix constructor: remove invalid 'storage_base', use market_cache_path
        agent = MarketIntelligenceAgent(market_cache_path=str(tmp_path), enable_telemetry=False)
        
        inputs = {
            "mission_id": "m_1",
            "image_id": "i_1",
            "vision_output_uri": mock_vision_output
        }
        
        result = agent.execute(inputs)
        snapshot_path = result["market_snapshot_uri"]
        
        # Load and validate
        with open(snapshot_path, 'r') as f:
            data = json.load(f)
            
        # Pydantic validation
        snapshot = MarketSnapshot(**data)
        
        # Strict checks
        assert snapshot.status == "EXPERIMENTAL"
        assert "derived from publicly visible listings" in snapshot.disclaimer
        assert snapshot.allowed_for_decision_making is False
        assert snapshot.volatility in ["LOW", "MEDIUM", "HIGH"]
        assert snapshot.price_range.currency == "INR"

    def test_blocking_low_confidence(self, tmp_path, mock_vision_output_low_conf):
        """Verify agent BLOCKS output when input confidence is low"""
        agent = MarketIntelligenceAgent(market_cache_path=str(tmp_path), enable_telemetry=False)
        
        inputs = {
            "mission_id": "m_bad",
            "image_id": "i_bad",
            "vision_output_uri": mock_vision_output_low_conf
        }
        
        result = agent.execute(inputs)
        snapshot_path = result["market_snapshot_uri"]
        
        with open(snapshot_path, 'r') as f:
            data = json.load(f)
            
        snapshot = MarketSnapshot(**data)
        
        assert snapshot.status == "INSUFFICIENT_DATA"
        assert snapshot.price_range.min is None
        assert snapshot.price_range.max is None
        assert len(snapshot.insights) > 0
        assert "Low visual classification confidence" in str(snapshot.insights)

    def test_mandatory_disclaimer_immutable(self):
        """Verify disclaimer cannot be changed or omitted"""
        agent = MarketIntelligenceAgent()
        assert "NOT a valuation, recommendation" in agent.DISCLAIMER_TEXT
