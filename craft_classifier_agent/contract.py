from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from uuid import UUID

class CraftClass(str, Enum):
    """Canonical Craft Classes (7 Approved + UNKNOWN)."""
    GOND = "GOND"
    KALIGHAT = "KALIGHAT"
    KANGRA = "KANGRA"
    KERALA_MURAL = "KERALA_MURAL"
    MADHUBANI = "MADHUBANI"
    PICHWAI = "PICHWAI"
    WARLI = "WARLI"
    UNKNOWN = "UNKNOWN"

class DecisionType(str, Enum):
    """Governance decision types based on confidence policy."""
    AUTO_ACCEPT = "AUTO_ACCEPT"
    REQUIRE_USER_CONFIRMATION = "REQUIRE_USER_CONFIRMATION"
    REJECT_UNCERTAIN = "REJECT_UNCERTAIN"

@dataclass
class AgentInput:
    """Input contract for the agent."""
    image_id: UUID
    image_data: bytes  # Raw bytes, agent handles PIL loading
    user_hints: Optional[Dict[str, Any]] = field(default_factory=dict)

@dataclass
class AgentOutput:
    """Output contract for the agent."""
    image_id: UUID
    predicted_class: CraftClass
    confidence_score: float
    top_k_alternatives: List[Dict[str, Any]]
    decision_type: DecisionType
    decision_reason: str
