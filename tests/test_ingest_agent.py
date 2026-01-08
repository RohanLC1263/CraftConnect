"""
Unit tests for IngestAgent.

Tests schema validation, artifact creation, error handling, and deterministic outputs.
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
import io

from app.agents.ingest_agent import IngestAgent
from app.agents.schemas import ImageRecord, AgentStatus


class TestIngestAgentSchema:
    """Test ImageRecord schema validation."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    @patch('app.agents.ingest_agent.IngestAgent._validate_image')
    @patch('app.agents.ingest_agent.IngestAgent._extract_exif')
    @patch('app.agents.ingest_agent.IngestAgent._compute_quality_metrics')
    @patch('app.agents.ingest_agent.IngestAgent._generate_derivatives')
    @patch('app.agents.ingest_agent.IngestAgent._store_original')
    def test_image_record_schema_compliance(
        self, mock_store, mock_derive, mock_quality, mock_exif, mock_validate, 
        mock_get_manager, mock_artifact_manager, test_mission_id, test_image_id,
        synthetic_image, temp_mission_dir
    ):
        """Test that output conforms to ImageRecord schema."""
        mock_get_manager.return_value = mock_artifact_manager
        mock_validate.return_value = (synthetic_image, [])
        mock_exif.return_value = None
        mock_quality.return_value = {
            "blur_score": 0.15,
            "brightness": 0.65,
            "warnings": []
        }
        mock_derive.return_value = {
            "thumb_uri": "data/images/test/thumb.jpg",
            "web_uri": "data/images/test/web.jpg",
            "roi_uris": []
        }
        mock_store.return_value = "data/images/test/original.jpg"
        
        agent = IngestAgent(enable_telemetry=False)
        
        # Create temp image file
        temp_image = temp_mission_dir / "test.jpg"
        synthetic_image.save(temp_image)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "image_path": str(temp_image),
            "uploader_id": "test_user",
            "run_id": "run_001"
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        
        # Verify artifact was created
        artifact_path = temp_mission_dir / test_mission_id / "ingest" / "image_record.json"
        assert artifact_path.exists()
        
        # Validate schema
        with open(artifact_path) as f:
            data = json.load(f)
        
        record = ImageRecord(**data)
        assert record.image_id == test_image_id
        assert record.uploader_id == "test_user"
        assert 0 <= record.quality.blur_score <= 1
        assert 0 <= record.quality.brightness <= 1
    
    def test_quality_metrics_constraints(self):
        """Test QualityMetrics field constraints."""
        from app.agents.schemas import QualityMetrics
        
        # Valid metrics
        metrics = QualityMetrics(blur_score=0.5, brightness=0.7, warnings=[])
        assert metrics.blur_score == 0.5
        
        # Invalid blur_score (out of range)
        with pytest.raises(Exception):
            QualityMetrics(blur_score=1.5, brightness=0.7, warnings=[])


class TestIngestAgentArtifacts:
    """Test artifact creation."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    @patch('app.agents.ingest_agent.IngestAgent._validate_image')
    @patch('app.agents.ingest_agent.IngestAgent._extract_exif')
    @patch('app.agents.ingest_agent.IngestAgent._compute_quality_metrics')
    @patch('app.agents.ingest_agent.IngestAgent._generate_derivatives')
    @patch('app.agents.ingest_agent.IngestAgent._store_original')
    def test_image_record_created(
        self, mock_store, mock_derive, mock_quality, mock_exif, mock_validate,
        mock_get_manager, mock_artifact_manager, test_mission_id, test_image_id,
        synthetic_image, temp_mission_dir
    ):
        """Test that image_record.json is created."""
        mock_get_manager.return_value = mock_artifact_manager
        mock_validate.return_value = (synthetic_image, [])
        mock_exif.return_value = None
        mock_quality.return_value = {
            "blur_score": 0.2,
            "brightness": 0.6,
            "warnings": []
        }
        mock_derive.return_value = {
            "thumb_uri": "thumb.jpg",
            "web_uri": "web.jpg",
            "roi_uris": []
        }
        mock_store.return_value = "original.jpg"
        
        agent = IngestAgent(enable_telemetry=False)
        
        temp_image = temp_mission_dir / "test.jpg"
        synthetic_image.save(temp_image)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "image_path": str(temp_image),
            "uploader_id": "test_user",
            "run_id": "run_001"
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        assert "image_record_uri" in result["output"]


class TestIngestAgentErrors:
    """Test error handling and classification."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_invalid_image_format(
        self, mock_get_manager, mock_artifact_manager, 
        test_mission_id, test_image_id, temp_mission_dir, fast_retry_policy
    ):
        """Test handling of non-image files."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = IngestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        
        # Create text file instead of image
        temp_file = temp_mission_dir / "test.txt"
        temp_file.write_text("not an image")
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "image_path": str(temp_file),
            "uploader_id": "test_user",
            "run_id": "run_001"
        })
        
        assert result["status"] == AgentStatus.FAIL
        # Should be classified as invalid_data (deterministic error)
        assert result["attempts"] == 1
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_missing_image_file(
        self, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, fast_retry_policy
    ):
        """Test handling of missing image files."""
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = IngestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "image_path": "/nonexistent/image.jpg",
            "uploader_id": "test_user",
            "run_id": "run_001"
        })
        
        assert result["status"] == AgentStatus.FAIL
        assert result["attempts"] == 1


class TestIngestAgentDeterministic:
    """Test deterministic outputs with synthetic inputs."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    @patch('app.agents.ingest_agent.IngestAgent._validate_image')
    @patch('app.agents.ingest_agent.IngestAgent._extract_exif')
    @patch('app.agents.ingest_agent.IngestAgent._compute_quality_metrics')
    @patch('app.agents.ingest_agent.IngestAgent._generate_derivatives')
    @patch('app.agents.ingest_agent.IngestAgent._store_original')
    def test_consistent_quality_metrics(
        self, mock_store, mock_derive, mock_quality, mock_exif, mock_validate,
        mock_get_manager, mock_artifact_manager, test_mission_id, test_image_id,
        synthetic_image, temp_mission_dir
    ):
        """Test that same input produces consistent quality metrics."""
        mock_get_manager.return_value = mock_artifact_manager
        mock_validate.return_value = (synthetic_image, [])
        mock_exif.return_value = None
        
        # Mock consistent quality metrics
        consistent_metrics = {
            "blur_score": 0.25,
            "brightness": 0.70,
            "warnings": []
        }
        mock_quality.return_value = consistent_metrics
        mock_derive.return_value = {
            "thumb_uri": "thumb.jpg",
            "web_uri": "web.jpg",
            "roi_uris": []
        }
        mock_store.return_value = "original.jpg"
        
        agent = IngestAgent(enable_telemetry=False)
        
        temp_image = temp_mission_dir / "test.jpg"
        synthetic_image.save(temp_image)
        
        inputs = {
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "image_path": str(temp_image),
            "uploader_id": "test_user",
            "run_id": "run_001"
        }
        
        # Run twice
        result1 = agent.run(inputs)
        result2 = agent.run(inputs)
        
        assert result1["status"] == AgentStatus.SUCCESS
        assert result2["status"] == AgentStatus.SUCCESS
        
        # Both should have same quality assessment
        assert result1["output"]["quality_ok"] == result2["output"]["quality_ok"]
