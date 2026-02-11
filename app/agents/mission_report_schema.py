"""
Mission Report Schema for Phase 7 Orchestration.

The MissionReport aggregates all artifacts from the pipeline:
1. Classification (identity)
2. Retrieval (knowledge)
3. Story Generation (narrative)
4. Audit Trail (execution metadata)
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.agents.schemas import get_current_timestamp

class MissionAuditTrail(BaseModel):
    """Execution metadata for the mission"""
    execution_start_time: str
    execution_end_time: str
    steps_completed: List[str]
    errors_encountered: List[str]
    agent_versions: Dict[str, str]

class MissionReport(BaseModel):
    """
    Comprehensive report for a single image analysis mission.
    Aggregates Classification, RAG, and Story Generation outputs.
    """
    mission_id: str
    image_id: str
    status: str = Field(..., description="SUCCESS, PARTIAL, FAILED, CURATED_CATALOG, or WORKING_DRAFT")
    created_at: str
    
    # 0. Asset Metadata
    image: Optional[str] = None  # URL path to input image (e.g. /data/missions/.../input.jpg)
    
    # 1. Classification Output
    predicted_class: str
    confidence_score: float
    decision_type: str  # AUTO_ACCEPT or REQUIRE_USER_CONFIRMATION
    
    # 2. Retrieval Output
    rag_retrieval_uri: Optional[str] = None
    retrieval_quality_summary: Optional[Dict[str, Any]] = None  # e.g. {"no_matches": False, "avg_similarity": 0.85}
    
    # 3. Story Generation Output
    story_text: Optional[str] = None
    citations: List[Dict[str, Any]] = Field(default_factory=list)
    story_confidence_level: Optional[str] = None  # HIGH, MEDIUM, LOW
    hedging_used: bool = False
    story_generation_status: Optional[str] = None  # SUCCESS | REJECTED | ERROR
    story_output_uri: Optional[str] = None
    
    # Error Information (for FAILED/PARTIAL)
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    suggested_action: Optional[str] = None

    # Audit & Fallbacks
    fallbacks_triggered: bool = False
    fallback_reasons: List[str] = Field(default_factory=list)
    demo_mode: bool = False  # Deprecated: Use llm_backend_used instead
    
    # LLM Backend Transparency (CRITICAL for auditability)
    llm_backend_used: Optional[str] = None  # "gemini" | "groq" | "ollama" | "mock" | "none"
    llm_fallback_reason: Optional[str] = None  # "quota_exceeded" | "service_unavailable" | "not_configured" | "all_llms_unavailable" | None
    
    # Marketplace Readiness (New Phase 8)
    marketplace_report: Optional[Dict[str, Any]] = None

    audit_trail: MissionAuditTrail

    class Config:
        json_schema_extra = {
            "example": {
                "mission_id": "mission_123",
                "image_id": "img_456",
                "status": "SUCCESS",
                "created_at": "2025-12-24T10:00:00Z",
                "predicted_class": "MADHUBANI",
                "confidence_score": 0.98,
                "decision_type": "AUTO_ACCEPT",
                "story_text": "This is a Madhubani painting...",
                "story_confidence_level": "HIGH",
                "fallbacks_triggered": False
            }
        }
