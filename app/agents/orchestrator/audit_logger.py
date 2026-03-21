
import logging
from typing import List, Tuple, Any, Dict, Optional
from datetime import datetime
from app.agents.schemas import get_current_timestamp
from app.utils.error_types import MissionStatus

logger = logging.getLogger(__name__)

class AuditLogger:
    """
    Tracks execution steps, errors, and status for a mission.
    """
    
    def __init__(self, mission_id: str):
        self.mission_id = mission_id
        self.steps: List[Tuple[str, str]] = []  # (timestamp, step_name)
        self.errors: List[str] = []
        self.status = MissionStatus.PENDING
        self.fallbacks_triggered = False
        self.fallback_reasons: List[str] = []
        self.agent_versions = {}  # Track agent versions during execution
        
    def log_step(self, step_name: str):
        """Log a successful step."""
        timestamp = get_current_timestamp()
        self.steps.append((timestamp, step_name))
        logger.info(f"[Mission {self.mission_id}] Step: {step_name}")
        
    def log_error(self, error: Any, context: str = ""):
        """Log an error."""
        error_msg = f"{context}: {str(error)}" if context else str(error)
        self.errors.append(error_msg)
        logger.error(f"[Mission {self.mission_id}] Error: {error_msg}")
        
    def log_agent_version(self, agent_name: str, version: str):
        """Track agent version for audit trail."""
        self.agent_versions[agent_name] = version
        logger.info(f"[Mission {self.mission_id}] Agent Version: {agent_name} v{version}")
        
    def set_status(self, status: MissionStatus):
        """Update mission status."""
        self.status = status
        
    def trigger_fallback(self, reason: str):
        """Record that a fallback was triggered."""
        self.fallbacks_triggered = True
        self.fallback_reasons.append(reason)
        logger.warning(f"[Mission {self.mission_id}] Fallback: {reason}")
        
    def get_audit_report(self) -> Dict[str, Any]:
        """Return current state of audit trail."""
        # Convert steps list to just step names for steps_completed
        steps_completed = [step_name for _, step_name in self.steps]
        
        return {
            "execution_start_time": self.steps[0][0] if self.steps else get_current_timestamp(),
            "execution_end_time": get_current_timestamp(),
            "steps_completed": steps_completed,
            "errors_encountered": self.errors,
            "agent_versions": self.agent_versions
        }
