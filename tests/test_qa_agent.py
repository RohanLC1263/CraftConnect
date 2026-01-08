"""
Unit tests for QAAgent.

Tests schema validation, artifact creation, and deterministic QA checks.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock

from app.agents.qa_agent import QAAgent
from app.agents.schemas import QAReport, AgentStatus


class TestQAAgentSchema:
    """Test QAReport schema validation."""
    
    def test_qa_report_schema_compliance(self):
        """Test that QAReport schema validates correctly."""
        data = {
            "image_id": "test_001",
            "checks": [
                {
                    "check_name": "platform_compliance",
                    "status": "PASS",
                    "details": "All platforms compliant"
                },
                {
                    "check_name": "content_quality",
                    "status": "WARN",
                    "details": "Minor spelling issues"
                }
            ],
            "overall_status": "WARN",
            "screenshots_uri": None,
            "remediation_steps": ["Fix spelling"],
            "created_at": "2024-01-01T00:00:00Z",
            "agent_version": "v1.0"
        }
        
        report = QAReport(**data)
        assert report.overall_status == "WARN"
        assert len(report.checks) == 2
    
    def test_overall_status_enum(self):
        """Test overall_status enum values."""
        data = {
            "image_id": "test_001",
            "checks": [],
            "overall_status": "HOLD",
            "remediation_steps": [],
            "created_at": "2024-01-01T00:00:00Z",
            "agent_version": "v1.0"
        }
        
        report = QAReport(**data)
        assert report.overall_status == "HOLD"


class TestQAAgentArtifacts:
    """Test artifact creation."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_qa_report_created(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, temp_mission_dir
    ):
        """Test that qa_report.json is created."""
        mock_get_manager.return_value = mock_artifact_manager
        
        # Create minimal export manifest
        export_manifest = {
            "image_id": test_image_id,
            "bundle_uri": "bundle.zip",
            "platforms": {
                "amazon": {
                    "title": "Test Product",
                    "description": "Test description",
                    "tags": ["test"],
                    "suggested_images": []
                }
            },
            "created_at": "2024-01-01T00:00:00Z",
            "agent_version": "v1.0"
        }
        
        agent = QAAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "export_manifest": export_manifest,
            "authenticity_report": None
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        assert "qa_report_uri" in result["output"]
        
        # Verify artifact exists
        qa_dir = temp_mission_dir / test_mission_id / "qa"
        assert (qa_dir / "qa_report.json").exists()


class TestQAAgentDeterministic:
    """Test deterministic QA checks."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_consistent_qa_checks(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id
    ):
        """Test that same manifest produces consistent QA results."""
        mock_get_manager.return_value = mock_artifact_manager
        
        export_manifest = {
            "image_id": test_image_id,
            "bundle_uri": "bundle.zip",
            "platforms": {
                "amazon": {
                    "title": "Handcrafted Pottery",
                    "description": "Beautiful handmade pottery piece",
                    "tags": ["pottery", "handmade"],
                    "suggested_images": []
                }
            },
            "created_at": "2024-01-01T00:00:00Z",
            "agent_version": "v1.0"
        }
        
        agent = QAAgent(enable_telemetry=False)
        
        inputs = {
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "export_manifest": export_manifest,
            "authenticity_report": None
        }
        
        result1 = agent.run(inputs)
        result2 = agent.run(inputs)
        
        assert result1["status"] == AgentStatus.SUCCESS
        assert result2["status"] == AgentStatus.SUCCESS
        assert result1["output"]["overall_status"] == result2["output"]["overall_status"]
        assert result1["output"]["num_checks"] == result2["output"]["num_checks"]
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_platform_compliance_check(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, temp_mission_dir
    ):
        """Test platform compliance checking logic."""
        mock_get_manager.return_value = mock_artifact_manager
        
        # Create manifest with overly long title (should fail Amazon limit)
        export_manifest = {
            "image_id": test_image_id,
            "bundle_uri": "bundle.zip",
            "platforms": {
                "amazon": {
                    "title": "A" * 300,  # Way too long
                    "description": "Test",
                    "tags": ["test"],
                    "suggested_images": []
                }
            },
            "created_at": "2024-01-01T00:00:00Z",
            "agent_version": "v1.0"
        }
        
        agent = QAAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "export_manifest": export_manifest,
            "authenticity_report": None
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        
        # Load QA report
        qa_path = temp_mission_dir / test_mission_id / "qa" / "qa_report.json"
        with open(qa_path) as f:
            report = json.load(f)
        
        # Should have checks
        assert len(report["checks"]) > 0
