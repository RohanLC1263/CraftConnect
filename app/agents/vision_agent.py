"""
DEPRECATED: VisionAgent

VisionAgent (Gemini Vision) has been removed in favor of CraftClassifierAgent (ViT model).
This file provides a compatibility shim that logs a deprecation warning and returns
empty results instead of crashing.

Issue 25: Legacy agent should not hard-crash; provide a shim for safety.
"""

import logging
import warnings
from typing import Dict, Any

logger = logging.getLogger(__name__)


class VisionAgent:
    """
    DEPRECATED: VisionAgent has been replaced by CraftClassifierAgent.
    
    This shim exists for backward compatibility. Any code importing VisionAgent
    should be updated to use CraftClassifierAgent via MissionOrchestratorAgent.
    """
    
    AGENT_NAME = "VisionAgent"
    AGENT_VERSION = "DEPRECATED"
    
    def __init__(self, *args, **kwargs):
        warnings.warn(
            "VisionAgent is deprecated. Use CraftClassifierAgent via MissionOrchestratorAgent instead.",
            DeprecationWarning,
            stacklevel=2
        )
        logger.warning(
            "DEPRECATED: VisionAgent instantiated. System now uses CraftClassifierAgent (ViT)."
        )
    
    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Return empty result with deprecation notice."""
        logger.warning("VisionAgent.execute() called on deprecated agent")
        return {
            "status": "DEPRECATED",
            "predicted_class": "UNKNOWN",
            "confidence_score": 0.0,
            "message": "VisionAgent is deprecated. Use CraftClassifierAgent instead."
        }
    
    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
