"""
Unit tests for PackagerAgent.

Tests schema validation, artifact creation, and deterministic outputs.
"""

import pytest
import json
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import Mock, patch, MagicMock

from app.agents.packager_agent import PackagerAgent
from app.agents.schemas import ExportManifest, AgentStatus


class TestPackagerSchema:
    """Test ExportManifest schema validation."""
    
    def test_export_manifest_schema_compliance(self):
        """Test that ExportManifest schema validates correctly."""
        data = {
            "image_id": "test_001",
            "bundle_uri": "data/missions/test/export_bundle.zip",
            "platforms": {
                "amazon": {
                    "title": "Handcrafted Pottery",
                    "description": "Beautiful handmade pottery",
                    "tags": ["pottery", "handmade"],
                    "suggested_images": []
                }
            },
            "created_at": "2024-01-01T00:00:00Z",
            "agent_version": "v1.0"
        }
        
        manifest = ExportManifest(**data)
        assert manifest.image_id == "test_001"
        assert "amazon" in manifest.platforms


class TestPackagerArtifacts:
    """Test artifact creation."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_export_artifacts_created(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_heritage_story,
        synthetic_pricing_recommendation, temp_mission_dir
    ):
        """Test that export manifest and bundle are created."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = PackagerAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "heritage_story": synthetic_heritage_story,
            "pricing_recommendation": synthetic_pricing_recommendation,
            "authenticity_report": None
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        assert "export_manifest_uri" in result["output"]
        assert "export_bundle_uri" in result["output"]
        
        # Verify artifacts exist
        packager_dir = temp_mission_dir / test_mission_id / "packager"
        assert (packager_dir / "export_manifest.json").exists()
        assert (packager_dir / "export_bundle.zip").exists()
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_bundle_contains_platform_files(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_heritage_story,
        synthetic_pricing_recommendation, temp_mission_dir
    ):
        """Test that ZIP bundle contains platform-specific files."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = PackagerAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "heritage_story": synthetic_heritage_story,
            "pricing_recommendation": synthetic_pricing_recommendation,
            "authenticity_report": None
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        
        # Check ZIP contents
        bundle_path = temp_mission_dir / test_mission_id / "packager" / "export_bundle.zip"
        with ZipFile(bundle_path, 'r') as zf:
            file_list = zf.namelist()
            # Should contain platform-specific files
            assert any("amazon" in f.lower() for f in file_list) or \
                   any("etsy" in f.lower() for f in file_list) or \
                   any("instagram" in f.lower() for f in file_list)


class TestPackagerDeterministic:
    """Test deterministic outputs."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_consistent_platform_formatting(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_heritage_story,
        synthetic_pricing_recommendation
    ):
        """Test that same inputs produce consistent platform formatting."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = PackagerAgent(enable_telemetry=False)
        
        inputs = {
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "heritage_story": synthetic_heritage_story,
            "pricing_recommendation": synthetic_pricing_recommendation,
            "authenticity_report": None
        }
        
        result1 = agent.run(inputs)
        result2 = agent.run(inputs)
        
        assert result1["status"] == AgentStatus.SUCCESS
        assert result2["status"] == AgentStatus.SUCCESS
        assert result1["output"]["platforms_packaged"] == result2["output"]["platforms_packaged"]
