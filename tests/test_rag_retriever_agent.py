"""
Unit tests for RAGRetrieverAgent.

Tests schema validation, artifact creation, and deterministic outputs.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock

from app.agents.rag_retriever_agent import RAGRetrieverAgent
from app.agents.schemas import RAGRetrieval, AgentStatus


class TestRAGRetrieverSchema:
    """Test RAGRetrieval schema validation."""
    
    def test_rag_retrieval_schema_compliance(self, synthetic_rag_retrieval):
        """Test that RAGRetrieval schema validates correctly."""
        retrieval = RAGRetrieval(**synthetic_rag_retrieval)
        assert retrieval.image_id == "test_img_001"
        assert len(retrieval.retrievals) == 2
        assert retrieval.retrievals[0].similarity == 0.89
    
    def test_similarity_constraints(self):
        """Test that similarity scores are constrained to 0-1."""
        from app.agents.schemas import Retrieval
        
        # Valid
        ret = Retrieval(source_id="test", text_snippet="text", similarity=0.5)
        assert ret.similarity == 0.5
        
        # Invalid: > 1
        with pytest.raises(Exception):
            Retrieval(source_id="test", text_snippet="text", similarity=1.5)


class TestRAGRetrieverArtifacts:
    """Test artifact creation."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    @patch('app.agents.rag_retriever_agent.RAGRetrieverAgent._load_heritage_db')
    @patch('app.agents.rag_retriever_agent.RAGRetrieverAgent._retrieve_passages')
    def test_rag_retrieval_created(
        self, mock_retrieve, mock_load_db, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_vision_output, temp_mission_dir
    ):
        """Test that rag_retrieval.json is created."""
        mock_get_manager.return_value = mock_artifact_manager
        mock_load_db.return_value = None
        mock_retrieve.return_value = [
            {
                "source_id": "heritage_001",
                "text_snippet": "Test snippet",
                "similarity": 0.89,
                "url": None
            }
        ]
        
        agent = RAGRetrieverAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "vision_output": synthetic_vision_output
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        assert "rag_retrieval_uri" in result["output"]
        
        artifact_path = temp_mission_dir / test_mission_id / "rag" / "rag_retrieval.json"
        assert artifact_path.exists()


class TestRAGRetrieverDeterministic:
    """Test deterministic outputs."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    @patch('app.agents.rag_retriever_agent.RAGRetrieverAgent._load_heritage_db')
    @patch('app.agents.rag_retriever_agent.RAGRetrieverAgent._retrieve_passages')
    def test_consistent_retrieval(
        self, mock_retrieve, mock_load_db, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_vision_output
    ):
        """Test that same vision output produces consistent retrievals."""
        mock_get_manager.return_value = mock_artifact_manager
        mock_load_db.return_value = None
        
        # Mock consistent retrievals
        consistent_retrievals = [
            {
                "source_id": "heritage_001",
                "text_snippet": "Pottery from Rajasthan",
                "similarity": 0.89,
                "url": None
            }
        ]
        mock_retrieve.return_value = consistent_retrievals
        
        agent = RAGRetrieverAgent(enable_telemetry=False)
        
        inputs = {
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "vision_output": synthetic_vision_output
        }
        
        result1 = agent.run(inputs)
        result2 = agent.run(inputs)
        
        assert result1["status"] == AgentStatus.SUCCESS
        assert result2["status"] == AgentStatus.SUCCESS
        assert result1["output"]["num_retrievals"] == result2["output"]["num_retrievals"]
    
    @patch('app.agents.base_agent.get_artifact_manager')
    @patch('app.agents.rag_retriever_agent.RAGRetrieverAgent._load_heritage_db')
    @patch('app.agents.rag_retriever_agent.RAGRetrieverAgent._retrieve_passages')
    def test_no_matches_flag(
        self, mock_retrieve, mock_load_db, mock_get_manager, mock_artifact_manager,
        test_mission_id, test_image_id, synthetic_vision_output, temp_mission_dir
    ):
        """Test no_matches flag when no retrievals found."""
        mock_get_manager.return_value = mock_artifact_manager
        mock_load_db.return_value = None
        mock_retrieve.return_value = []
        
        agent = RAGRetrieverAgent(enable_telemetry=False)
        
        result = agent.run({
            "mission_id": test_mission_id,
            "image_id": test_image_id,
            "vision_output": synthetic_vision_output
        })
        
        assert result["status"] == AgentStatus.SUCCESS
        assert result["output"]["no_matches"] is True
