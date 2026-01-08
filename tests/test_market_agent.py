"""
Unit tests for MarketAgent.

Tests schema validation, artifact creation, and deterministic outputs.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock

from app.agents.market_agent import MarketAgent
from app.agents.schemas import PricingRecommendation, BuyerPersona, TrendSummary, AgentStatus


class TestMarketAgentSchema:
    """Test market artifact schema validation."""
    
    def test_pricing_recommendation_schema(self, synthetic_pricing_recommendation):
        """Test PricingRecommendation schema."""
        pricing = PricingRecommendation(**synthetic_pricing_recommendation)
        assert pricing.quality_level == "intermediate"
        assert pricing.recommended_price == 2800.0
        assert len(pricing.price_range) == 2
    
    def test_quality_level_enum(self):
        """Test quality_level enum values."""
        data = {
            "image_id": "test_001",
            "quality_level": "expert",
            "market_median": 5000.0,
            "recommended_price": 5500.0,
            "price_range": [4500.0, 6500.0],
            "currency": "INR",
            "target_markets": ["international"],
            "market_refs": [],
            "agent_version": "v1.0",
            "created_at": "2024-01-01T00:00:00Z"
        }
        
        pricing = PricingRecommendation(**data)
        assert pricing.quality_level == "expert"
    
    def test_trend_direction_enum(self):
        """Test trend_direction enum values."""
        data = {
            "image_id": "test_001",
            "trend_direction": "increasing",
            "justification": "Growing demand",
            "created_at": "2024-01-01T00:00:00Z"
        }
        
        trend = TrendSummary(**data)
        assert trend.trend_direction == "increasing"


class TestMarketAgentArtifacts:
    """Test artifact creation."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_all_market_artifacts_created(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_vision_output, temp_mission_dir
    ):
        """Test that all market artifacts are created."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = MarketAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "vision_output": synthetic_vision_output
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        assert "pricing_recommendation_uri" in result["output"]
        assert "buyer_persona_uri" in result["output"]
        assert "trend_summary_uri" in result["output"]
        
        # Verify artifacts exist
        market_dir = temp_mission_dir / test_mission_id / "market"
        assert (market_dir / "pricing_recommendation.json").exists()
        assert (market_dir / "buyer_persona.json").exists()
        assert (market_dir / "trend_summary.json").exists()


class TestMarketAgentDeterministic:
    """Test deterministic outputs."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_consistent_pricing(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_vision_output
    ):
        """Test that same vision output produces consistent pricing."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = MarketAgent(enable_telemetry=False)
        
        inputs = {
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "vision_output": synthetic_vision_output
        }
        
        result1 = agent.run(inputs)
        result2 = agent.run(inputs)
        
        assert result1["status"] == AgentStatus.SUCCESS
        assert result2["status"] == AgentStatus.SUCCESS
        assert result1["output"]["recommended_price"] == result2["output"]["recommended_price"]
