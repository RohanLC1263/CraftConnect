"""
CraftConnect Agent System

Production-grade multi-agent architecture for heritage craft analysis.
Each agent is atomic, produces verifiable artifacts, and follows strict schemas.
"""

from app.agents.base_agent import BaseAgent
from app.agents.artifact_manager import ArtifactManager

__all__ = ["BaseAgent", "ArtifactManager"]
