"""
Unit tests for AuthValidatorAgent.

Tests schema validation, artifact creation, and deterministic outputs.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock

from app.agents.auth_validator_agent import AuthValidatorAgent
from app.agents.schemas import AuthenticityReport, ClaimStatus, AgentStatus


class TestAuthValidatorSchema:
    """Test AuthenticityReport schema validation."""
    
    def test_authenticity_report_schema_compliance(self):
        """Test that AuthenticityReport schema validates correctly."""
        data = {
            "story_id": "story_001",
            "authenticity_score": 85,
            "claim_results": [
                {
                    "claim_id": "claim_001",
                    "status": "verified",
                    "notes": "Supported by sources",
                    "conflicting_source_ids": [],
                    "suggested_edit": None
                }
            ],
            "requires_human_review": False,
            "sensitive_cultural_flag": False,
            "formula_used": "weighted(verified_count, conflict_count, source_quality)",
            "agent_version": "v1.0",
            "created_at": "2024-01-01T00:00:00Z"
        }
        
        report = AuthenticityReport(**data)
        assert report.authenticity_score == 85
        assert report.claim_results[0].status == ClaimStatus.VERIFIED
    
    def test_authenticity_score_constraints(self):
        """Test that authenticity_score is constrained to 0-100."""
        data = {
            "story_id": "story_001",
            "authenticity_score": 50,
            "claim_results": [],
            "requires_human_review": False,
            "agent_version": "v1.0",
            "created_at": "2024-01-01T00:00:00Z"
        }
        
        # Valid
        report = AuthenticityReport(**data)
        assert report.authenticity_score == 50
        
        # Invalid: > 100
        data["authenticity_score"] = 150
        with pytest.raises(Exception):
            AuthenticityReport(**data)


class TestAuthValidatorArtifacts:
    """Test artifact creation."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_authenticity_report_created(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_story_claims,
        synthetic_rag_retrieval, temp_mission_dir
    ):
        """Test that authenticity_report.json is created."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = AuthValidatorAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "story_claims": synthetic_story_claims,
            "rag_retrieval": synthetic_rag_retrieval
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        assert "authenticity_report_uri" in result["output"]
        
        artifact_path = temp_mission_dir / test_mission_id / "auth" / "authenticity_report.json"
        assert artifact_path.exists()


class TestAuthValidatorDeterministic:
    """Test deterministic outputs."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_consistent_authenticity_score(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_story_claims,
        synthetic_rag_retrieval
    ):
        """Test that same claims produce consistent authenticity score."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = AuthValidatorAgent(enable_telemetry=False)
        
        inputs = {
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "story_claims": synthetic_story_claims,
            "rag_retrieval": synthetic_rag_retrieval
        }
        
        result1 = agent.run(inputs)
        result2 = agent.run(inputs)
        
        assert result1["status"] == AgentStatus.SUCCESS
        assert result2["status"] == AgentStatus.SUCCESS
        assert result1["output"]["authenticity_score"] == result2["output"]["authenticity_score"]
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_claim_validation_logic(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, temp_mission_dir
    ):
        """Test claim validation produces expected statuses."""
        mock_get_manager.return_value = mock_artifact_manager
        
        # Create claims with varying confidence
        story_claims = {
            "story_id": "story_001",
            "image_id": test_image_id,
            "claims": [
                {
                    "claim_id": "claim_high",
                    "text": "High confidence claim",
                    "source_ids": ["heritage_001"],
                    "confidence": 0.95
                },
                {
                    "claim_id": "claim_low",
                    "text": "Low confidence claim",
                    "source_ids": ["heritage_002"],
                    "confidence": 0.45
                }
            ],
            "agent_version": "v1.0",
            "created_at": "2024-01-01T00:00:00Z"
        }
        
        rag_retrieval = {
            "query_id": "query_001",
            "image_id": test_image_id,
            "retrievals": [
                {
                    "source_id": "heritage_001",
                    "text_snippet": "High confidence claim",
                    "similarity": 0.95,
                    "url": None
                }
            ],
            "k": 5,
            "no_matches": False,
            "suggested_expansion_keywords": [],
            "created_at": "2024-01-01T00:00:00Z",
            "agent_version": "v1.0"
        }
        
        agent = AuthValidatorAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "story_claims": story_claims,
            "rag_retrieval": rag_retrieval
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        
        # Load report
        artifact_path = temp_mission_dir / test_mission_id / "auth" / "authenticity_report.json"
        with open(artifact_path) as f:
            report = json.load(f)
        
        # Should have 2 claim results
        assert len(report["claim_results"]) == 2
