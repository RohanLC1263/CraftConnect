"""
Base Agent Class for CraftConnect Agent System

All agents inherit from BaseAgent and implement the execute() method.
Provides standard interface, retry logic, error handling, and artifact creation.
"""

import logging
import time
import uuid
import json
import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
from enum import Enum

from app.agents.schemas import AgentStatus, get_current_timestamp
from app.agents.artifact_manager import get_artifact_manager
from app.agents.telemetry import get_telemetry_tracker, estimate_tokens
from app.api.gemini_observability import GeminiContext


logger = logging.getLogger(__name__)


class RetryPolicy:
    """Retry policy configuration for agents"""
    
    def __init__(
        self,
        max_attempts: int = 3,
        base_delay_ms: int = 2000,
        exponential_backoff: bool = True,
        transient_errors: Optional[list] = None
    ):
        self.max_attempts = max_attempts
        self.base_delay_ms = base_delay_ms
        self.exponential_backoff = exponential_backoff
        self.transient_errors = transient_errors or [
            "timeout", "rate_limit", "network_error", "api_unavailable"
        ]
    
    def get_delay_ms(self, attempt: int) -> int:
        """Calculate delay for retry attempt"""
        if self.exponential_backoff:
            # 2s → 8s → 32s
            return self.base_delay_ms * (4 ** (attempt - 1))
        return self.base_delay_ms
    
    def is_transient_error(self, error_code: str) -> bool:
        """Check if error is transient and should be retried"""
        return error_code.lower() in [e.lower() for e in self.transient_errors]


class BaseAgent(ABC):
    """
    Base class for all CraftConnect agents.
    
    All agents must implement:
    - execute(inputs: Dict) -> Dict: Main execution logic
    - get_agent_name() -> str: Agent identifier
    - get_agent_version() -> str: Agent version
    
    Agents automatically get:
    - Retry logic with exponential backoff
    - Error handling and logging
    - Artifact creation helpers
    - Telemetry tracking
    """
    
    def __init__(
        self,
        retry_policy: Optional[RetryPolicy] = None,
        enable_telemetry: bool = True
    ):
        self.retry_policy = retry_policy or RetryPolicy()
        self.enable_telemetry = enable_telemetry
        self.artifact_manager = get_artifact_manager()
        self.logger = logging.getLogger(self.get_agent_name())
    
    @abstractmethod
    def get_agent_name(self) -> str:
        """Return agent name (e.g., 'VisionAgent')"""
        pass
    
    @abstractmethod
    def get_agent_version(self) -> str:
        """Return agent version (e.g., 'v1.0')"""
        pass
    
    @abstractmethod
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute agent logic (Async).
        
        Args:
            inputs: Input dictionary containing required parameters
        
        Returns:
            Output dictionary with results and artifacts
        """
        pass
    
    def validate_inputs(self, inputs: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate input parameters.
        
        Returns:
            (is_valid, error_message)
        
        Note: Base validation is minimal. Override in subclasses for specific validation.
        OrchestratorAgent generates mission_id/image_id internally, so they're not required here.
        """
        # Minimal validation - subclasses should override for specific requirements
        return True, None
    
    async def run(
        self,
        inputs: Dict[str, Any],
        mission_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run agent with retry logic and error handling (Async).
        
        Returns:
            {
                "status": "SUCCESS" | "WARN" | "FAIL",
                "output": {...},  # Agent-specific output
                "error_code": str (if failed),
                "error_message": str (if failed),
                "attempts": int,
                "run_time_ms": int,
                "agent_version": str,
                "timestamp": str
            }
        """
        start_time = time.time()
        attempt = 0
        last_error = None
        last_error_code = None

        # Use mission_id from inputs if not provided
        if mission_id is None:
            mission_id = inputs.get("mission_id")

        with GeminiContext(mission_id=mission_id, agent_name=self.get_agent_name()):
            # Validate inputs
            is_valid, error_msg = self.validate_inputs(inputs)
            if not is_valid:
                return {
                    "status": AgentStatus.FAIL,
                    "error_code": "invalid_input",
                    "error_message": error_msg,
                    "attempts": 0,
                    "run_time_ms": 0,
                    "agent_version": self.get_agent_version(),
                    "timestamp": get_current_timestamp()
                }
            
            # Retry loop
            while attempt < self.retry_policy.max_attempts:
                attempt += 1
                
                try:
                    self.logger.info(
                        f"{self.get_agent_name()} executing (attempt {attempt}/{self.retry_policy.max_attempts})"
                    )
                    
                    # Execute agent logic (awaited)
                    output = await self.execute(inputs)
                    
                    # Success
                    run_time_ms = int((time.time() - start_time) * 1000)
                    
                    result = {
                        "status": AgentStatus.SUCCESS,
                        "output": output,
                        "attempts": attempt,
                        "run_time_ms": run_time_ms,
                        "agent_version": self.get_agent_version(),
                        "timestamp": get_current_timestamp()
                    }
                    
                    self.logger.info(
                        f"{self.get_agent_name()} completed successfully in {run_time_ms}ms"
                    )
                    
                    # Track telemetry
                    self._track_telemetry(
                        mission_id=mission_id,
                        run_time_ms=run_time_ms,
                        status=AgentStatus.SUCCESS,
                        inputs=inputs,
                        output=output
                    )
                    
                    return result
                    
                except Exception as e:
                    last_error = str(e)
                    last_error_code = self._classify_error(e)
                    
                    self.logger.warning(
                        f"{self.get_agent_name()} attempt {attempt} failed: {last_error_code} - {last_error}"
                    )
                    
                    # Check if we should retry
                    if attempt < self.retry_policy.max_attempts:
                        if self.retry_policy.is_transient_error(last_error_code):
                            delay_ms = self.retry_policy.get_delay_ms(attempt)
                            self.logger.info(f"Retrying in {delay_ms}ms...")
                            await asyncio.sleep(delay_ms / 1000.0)
                            continue
                        else:
                            # Deterministic error - don't retry
                            self.logger.error(
                                f"Deterministic error detected ({last_error_code}), aborting retries"
                            )
                            break
            
            # All attempts failed
            run_time_ms = int((time.time() - start_time) * 1000)
            
            # Track telemetry for failure
            self._track_telemetry(
                mission_id=mission_id,
                run_time_ms=run_time_ms,
                status=AgentStatus.FAIL,
                inputs=inputs,
                error_code=last_error_code
            )
            
            return {
                "status": AgentStatus.FAIL,
                "error_code": last_error_code,
                "error_message": last_error,
                "attempts": attempt,
                "run_time_ms": run_time_ms,
                "agent_version": self.get_agent_version(),
                "timestamp": get_current_timestamp(),
                "suggested_action": self._get_suggested_action(last_error_code)
            }
    
    def _classify_error(self, exception: Exception) -> str:
        """Classify exception into error code"""
        error_str = str(exception).lower()
        
        if "timeout" in error_str:
            return "timeout"
        elif "rate" in error_str and "limit" in error_str:
            return "rate_limit"
        elif "network" in error_str or "connection" in error_str:
            return "network_error"
        elif "api" in error_str and ("unavailable" in error_str or "error" in error_str):
            return "api_unavailable"
        elif "invalid" in error_str or "validation" in error_str:
            return "invalid_data"
        elif "not found" in error_str or "missing" in error_str:
            return "missing_resource"
        else:
            return "unknown_error"
    
    def _get_suggested_action(self, error_code: str) -> str:
        """Get suggested action for error code"""
        suggestions = {
            "timeout": "Increase timeout or check network connectivity",
            "rate_limit": "Wait and retry later, or increase quota",
            "network_error": "Check network connectivity and retry",
            "api_unavailable": "Check API status and retry later",
            "invalid_data": "Validate input data and fix errors",
            "missing_resource": "Ensure all required resources are available",
            "unknown_error": "Review logs and contact support if issue persists"
        }
        return suggestions.get(error_code, "Review error logs for details")
    
    def create_artifact(
        self,
        mission_id: str,
        artifact_name: str,
        data: Dict[str, Any],
        validate: bool = True
    ) -> Path:
        """
        Create artifact in mission directory.
        
        Args:
            mission_id: Mission identifier
            artifact_name: Artifact filename
            data: Artifact data
            validate: Whether to validate against schema
        
        Returns:
            Path to created artifact
        """
        agent_subdir = self.get_agent_name().lower().replace("agent", "")
        return self.artifact_manager.save_artifact(
            mission_id=mission_id,
            agent_name=agent_subdir,
            artifact_name=artifact_name,
            data=data,
            validate=validate
        )
    
    def create_text_artifact(
        self,
        mission_id: str,
        filename: str,
        content: str
    ) -> Path:
        """Create text artifact (e.g., markdown)"""
        agent_subdir = self.get_agent_name().lower().replace("agent", "")
        return self.artifact_manager.save_text_artifact(
            mission_id=mission_id,
            agent_name=agent_subdir,
            filename=filename,
            content=content
        )
    
    def create_binary_artifact(
        self,
        mission_id: str,
        filename: str,
        data: bytes
    ) -> Path:
        """Create binary artifact (e.g., audio, image)"""
        agent_subdir = self.get_agent_name().lower().replace("agent", "")
        return self.artifact_manager.save_binary_artifact(
            mission_id=mission_id,
            agent_name=agent_subdir,
            filename=filename,
            data=data
        )
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get agent metadata for provenance tracking"""
        return {
            "agent_name": self.get_agent_name(),
            "agent_version": self.get_agent_version(),
            "timestamp": get_current_timestamp()
        }
    
    def _track_telemetry(
        self,
        mission_id: Optional[str],
        run_time_ms: int,
        status: str,
        inputs: Dict[str, Any],
        output: Optional[Dict[str, Any]] = None,
        error_code: Optional[str] = None
    ):
        """Track telemetry for this agent run"""
        if not self.enable_telemetry or not mission_id:
            return
        
        try:
            # Estimate tokens from inputs/outputs
            input_text = json.dumps(inputs)
            tokens_input = estimate_tokens(input_text)
            
            tokens_output = 0
            if output:
                output_text = json.dumps(output)
                tokens_output = estimate_tokens(output_text)
            
            tracker = get_telemetry_tracker()
            tracker.track_agent_run(
                mission_id=mission_id,
                agent_name=self.get_agent_name(),
                tokens_input=tokens_input,
                tokens_output=tokens_output,
                model_id="gemini-1.5-flash",
                run_time_ms=run_time_ms,
                status=status,
                error_code=error_code
            )
        except Exception as e:
            self.logger.warning(f"Telemetry tracking failed: {e}")
