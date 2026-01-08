"""
Unit tests for BaseAgent functionality.

Tests retry behavior, error classification, telemetry, and artifact helpers.
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from app.agents.base_agent import BaseAgent, RetryPolicy
from app.agents.schemas import AgentStatus


class TestAgent(BaseAgent):
    """Concrete test implementation of BaseAgent."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.execute_count = 0
    
    def get_agent_name(self):
        return "TestAgent"
    
    def get_agent_version(self):
        return "v1.0-test"
    
    def execute(self, inputs):
        self.execute_count += 1
        if inputs.get("should_fail"):
            error_type = inputs.get("error_type", "unknown")
            raise Exception(f"{error_type} error occurred")
        return {"result": "success", "input_echo": inputs.get("data")}


class TestRetryPolicy:
    """Test RetryPolicy configuration."""
    
    def test_default_policy(self):
        policy = RetryPolicy()
        assert policy.max_attempts == 3
        assert policy.base_delay_ms == 2000
        assert policy.exponential_backoff is True
    
    def test_exponential_backoff_delays(self):
        policy = RetryPolicy(base_delay_ms=100)
        assert policy.get_delay_ms(1) == 100  # 100 * 4^0
        assert policy.get_delay_ms(2) == 400  # 100 * 4^1
        assert policy.get_delay_ms(3) == 1600  # 100 * 4^2
    
    def test_linear_backoff(self):
        policy = RetryPolicy(base_delay_ms=100, exponential_backoff=False)
        assert policy.get_delay_ms(1) == 100
        assert policy.get_delay_ms(2) == 100
        assert policy.get_delay_ms(3) == 100
    
    def test_transient_error_detection(self):
        policy = RetryPolicy()
        assert policy.is_transient_error("timeout") is True
        assert policy.is_transient_error("rate_limit") is True
        assert policy.is_transient_error("network_error") is True
        assert policy.is_transient_error("api_unavailable") is True
        assert policy.is_transient_error("invalid_data") is False
        assert policy.is_transient_error("unknown_error") is False


class TestBaseAgentRetry:
    """Test retry behavior with exponential backoff."""
    
    def test_success_no_retry(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"data": "test"})
        
        assert result["status"] == AgentStatus.SUCCESS
        assert result["attempts"] == 1
        assert agent.execute_count == 1
    
    def test_transient_error_retry(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        
        # First 2 attempts fail with timeout, 3rd succeeds
        call_count = [0]
        original_execute = agent.execute
        
        def mock_execute(inputs):
            call_count[0] += 1
            if call_count[0] < 3:
                raise Exception("timeout error")
            return original_execute(inputs)
        
        agent.execute = mock_execute
        
        result = agent.run({"data": "test"})
        
        assert result["status"] == AgentStatus.SUCCESS
        assert result["attempts"] == 3
        assert call_count[0] == 3
    
    def test_deterministic_error_no_retry(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "invalid_data"})
        
        assert result["status"] == AgentStatus.FAIL
        assert result["attempts"] == 1  # No retry for deterministic errors
        assert result["error_code"] == "invalid_data"
    
    def test_max_attempts_exceeded(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "timeout"})
        
        assert result["status"] == AgentStatus.FAIL
        assert result["attempts"] == 3
        assert result["error_code"] == "timeout"
    
    def test_exponential_backoff_timing(self):
        # Test with very small delays to verify exponential growth
        policy = RetryPolicy(max_attempts=3, base_delay_ms=10, exponential_backoff=True)
        agent = TestAgent(retry_policy=policy, enable_telemetry=False)
        
        start_time = time.time()
        result = agent.run({"should_fail": True, "error_type": "timeout"})
        elapsed_ms = (time.time() - start_time) * 1000
        
        # Should have delays: 10ms + 40ms = 50ms minimum
        assert elapsed_ms >= 50
        assert result["attempts"] == 3


class TestErrorClassification:
    """Test error classification into error codes."""
    
    def test_timeout_classification(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "timeout"})
        assert result["error_code"] == "timeout"
    
    def test_rate_limit_classification(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "rate limit exceeded"})
        assert result["error_code"] == "rate_limit"
    
    def test_network_error_classification(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "network connection failed"})
        assert result["error_code"] == "network_error"
    
    def test_api_unavailable_classification(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "api unavailable"})
        assert result["error_code"] == "api_unavailable"
    
    def test_invalid_data_classification(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "invalid input data"})
        assert result["error_code"] == "invalid_data"
    
    def test_missing_resource_classification(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "file not found"})
        assert result["error_code"] == "missing_resource"
    
    def test_unknown_error_classification(self, fast_retry_policy):
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=False)
        result = agent.run({"should_fail": True, "error_type": "something weird"})
        assert result["error_code"] == "unknown_error"


class TestArtifactHelpers:
    """Test artifact creation helper methods."""
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_create_artifact(self, mock_get_manager, test_mission_id, mock_artifact_manager):
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = TestAgent(enable_telemetry=False)
        data = {"test": "data"}
        
        result = agent.create_artifact(
            mission_id=test_mission_id,
            artifact_name="test.json",
            data=data
        )
        
        assert result.exists()
        assert result.name == "test.json"
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_create_text_artifact(self, mock_get_manager, test_mission_id, mock_artifact_manager):
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = TestAgent(enable_telemetry=False)
        content = "Test content"
        
        result = agent.create_text_artifact(
            mission_id=test_mission_id,
            filename="test.txt",
            content=content
        )
        
        assert result.exists()
        assert result.read_text() == content
    
    @patch('app.agents.base_agent.get_artifact_manager')
    def test_create_binary_artifact(self, mock_get_manager, test_mission_id, mock_artifact_manager):
        mock_get_manager.return_value = mock_artifact_manager
        
        agent = TestAgent(enable_telemetry=False)
        data = b"binary data"
        
        result = agent.create_binary_artifact(
            mission_id=test_mission_id,
            filename="test.bin",
            data=data
        )
        
        assert result.exists()
        assert result.read_bytes() == data


class TestTelemetry:
    """Test telemetry tracking."""
    
    @patch('app.agents.base_agent.get_telemetry_tracker')
    def test_telemetry_on_success(self, mock_get_tracker, test_mission_id, mock_telemetry):
        mock_get_tracker.return_value = mock_telemetry
        
        agent = TestAgent(enable_telemetry=True)
        result = agent.run({"data": "test"}, mission_id=test_mission_id)
        
        assert result["status"] == AgentStatus.SUCCESS
        mock_telemetry.track_agent_run.assert_called_once()
        
        call_args = mock_telemetry.track_agent_run.call_args[1]
        assert call_args["mission_id"] == test_mission_id
        assert call_args["agent_name"] == "TestAgent"
        assert call_args["status"] == AgentStatus.SUCCESS
    
    @patch('app.agents.base_agent.get_telemetry_tracker')
    def test_telemetry_on_failure(self, mock_get_tracker, test_mission_id, mock_telemetry, fast_retry_policy):
        mock_get_tracker.return_value = mock_telemetry
        
        agent = TestAgent(retry_policy=fast_retry_policy, enable_telemetry=True)
        result = agent.run(
            {"should_fail": True, "error_type": "timeout"},
            mission_id=test_mission_id
        )
        
        assert result["status"] == AgentStatus.FAIL
        mock_telemetry.track_agent_run.assert_called_once()
        
        call_args = mock_telemetry.track_agent_run.call_args[1]
        assert call_args["status"] == AgentStatus.FAIL
        assert call_args["error_code"] == "timeout"
    
    def test_telemetry_disabled(self, test_mission_id):
        agent = TestAgent(enable_telemetry=False)
        result = agent.run({"data": "test"}, mission_id=test_mission_id)
        
        # Should succeed without telemetry tracking
        assert result["status"] == AgentStatus.SUCCESS
