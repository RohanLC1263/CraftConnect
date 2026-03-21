"""
Artifact Schemas for CraftConnect Agent System

All schemas follow the Antigravity Agent Plan specification.
Every artifact includes: agent_version, created_at, and mission/image identifiers.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, validator
from enum import Enum


# ===========================
# Enums
# ===========================

class AgentStatus(str, Enum):
    SUCCESS = "SUCCESS"
    WARN = "WARN"
    FAIL = "FAIL"


class MissionStatus(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"



class ClaimStatus(str, Enum):
    VERIFIED = "verified"
    NEEDS_REVIEW = "needs_review"
    CONFLICT = "conflict"


# ===========================
# Strict Typing Core Models
# ===========================

class MissionInput(BaseModel):
    """Standardized input for Mission Execution"""
    mission_id: str = Field(..., description="Unique UUID for the mission")
    image_path: str = Field(..., description="Local filesystem path to the input image")
    user_hints: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Optional user-provided context hints")

    @validator("image_path")
    def validate_path(cls, v):
        if not v:
            raise ValueError("image_path cannot be empty")
        return v


class AgentRequest(BaseModel):
    """Standardized request format for all Agents"""
    mission_id: str
    inputs: Dict[str, Any]
    agent_name: Optional[str] = None


class AgentResponse(BaseModel):
    """Standardized response format for all Agents"""
    status: AgentStatus
    output: Dict[str, Any] = Field(default_factory=dict)
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)



# ===========================
# IngestAgent Output
# ===========================

class ExifData(BaseModel):
    camera: Optional[str] = None
    gps: Optional[Dict[str, float]] = None
    timestamp: Optional[str] = None


class QualityMetrics(BaseModel):
    blur_score: float = Field(..., ge=0.0, le=1.0, description="0=sharp, 1=blurry")
    brightness: float = Field(..., ge=0.0, le=1.0, description="0=dark, 1=bright")
    warnings: List[str] = Field(default_factory=list)


class DerivedImages(BaseModel):
    thumb_uri: str
    web_uri: str
    roi_uris: List[str] = Field(default_factory=list)


class ImageRecord(BaseModel):
    """IngestAgent output artifact"""
    run_id: str
    image_id: str
    uploader_id: str
    original_uri: str
    derived: DerivedImages
    exif: Optional[ExifData] = None
    quality: QualityMetrics
    created_at: str
    agent_version: str


# ===========================
# VisionAgent Output
# ===========================

class Prediction(BaseModel):
    label: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class MaterialPrediction(BaseModel):
    material: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class TechniquePrediction(BaseModel):
    technique: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class RegionCandidate(BaseModel):
    region: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class VisionOutput(BaseModel):
    """CraftClassifierAgent / Orchestrator vision output artifact (Issue 25: clarified producer)"""
    image_id: str
    predictions: List[Prediction] = Field(..., min_items=1, max_items=3)
    materials: List[MaterialPrediction] = Field(default_factory=list)
    techniques: List[TechniquePrediction] = Field(default_factory=list)
    region_candidates: List[RegionCandidate] = Field(default_factory=list)
    attention_overlay_uri: Optional[str] = None
    low_confidence: bool = False
    warning: Optional[str] = None
    agent_version: str
    created_at: str


# ===========================
# RAGRetrieverAgent Output
# ===========================

class Retrieval(BaseModel):
    source_id: str
    text_snippet: str
    similarity: float = Field(..., ge=0.0, le=1.0)
    url: Optional[str] = None
    source_tier: int = Field(default=3, ge=1, le=4, description="1=GI Registry, 2=Museum, 3=Community, 4=Wikipedia")
    craft_class: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RetrievalQuality(BaseModel):
    """Metrics for retrieval quality assessment (Issue 18: aligned with RAG output)"""
    no_matches: bool = False
    avg_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    source_tier_distribution: Dict[str, int] = Field(default_factory=dict)
    coverage: List[str] = Field(default_factory=list)
    # Issue 18: Fields produced by RAGRetrieverAgent
    blocked_content_detected: bool = False
    blocked_reason: Optional[str] = None
    blocked_claim_id: Optional[str] = None
    sources_used_count: int = 0


class DownstreamInstructions(BaseModel):
    """Instructions for downstream LLM"""
    confidence_level: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    hedging_required: bool = False
    allowed_claim_types: List[str] = Field(default_factory=list)
    disallowed_claim_types: List[str] = Field(default_factory=list)
    citation_required: bool = True


class RAGRetrieval(BaseModel):
    """RAGRetrieverAgent output artifact (Phase 5B enhanced)"""
    query_id: str
    image_id: str
    craft_identity: Dict[str, Any] = Field(default_factory=dict)  # From CraftClassifierAgent
    retrievals: List[Retrieval] = Field(default_factory=list)
    k: int = 5
    retrieval_quality: RetrievalQuality = Field(default_factory=RetrievalQuality)
    downstream_instructions: DownstreamInstructions = Field(default_factory=DownstreamInstructions)
    suggested_expansion_keywords: List[str] = Field(default_factory=list)
    created_at: str
    agent_version: str
    
    # Backward compatibility
    @property
    def no_matches(self) -> bool:
        return self.retrieval_quality.no_matches



# ===========================
# MarketIntelligenceAgent Output
# ===========================

class MarketPriceRange(BaseModel):
    min: Optional[int] = None
    max: Optional[int] = None
    currency: str = "INR"


class MarketSnapshot(BaseModel):
    """MarketIntelligenceAgent output artifact"""
    status: Literal["EXPERIMENTAL", "INSUFFICIENT_DATA"]
    confidence: float
    volatility: str  # "MEDIUM", "HIGH"
    last_updated: str
    sources_used: List[str] = Field(default_factory=list)
    excluded_sources: List[str] = Field(default_factory=list)
    price_range: MarketPriceRange
    insights: List[str] = Field(default_factory=list)
    disclaimer: str
    allowed_for_decision_making: bool = False
    agent_version: str
    created_at: str


# ===========================
# StoryGenAgent Output
# ===========================

class Claim(BaseModel):
    claim_id: str
    text: str
    source_ids: List[str]
    confidence: float = Field(..., ge=0.0, le=1.0)


class StoryClaims(BaseModel):
    """StoryGenAgent claims artifact"""
    story_id: str
    image_id: str
    claims: List[Claim]
    agent_version: str
    created_at: str


class StoryProvenance(BaseModel):
    """StoryGenAgent provenance artifact"""
    story_id: str
    rag_prompt_text: str
    model_id: str
    retrieval_ids: List[str]
    temperature: float
    max_tokens: int
    created_at: str


# ===========================
# AuthValidatorAgent Output
# ===========================

class ClaimResult(BaseModel):
    claim_id: str
    status: ClaimStatus
    notes: str
    conflicting_source_ids: List[str] = Field(default_factory=list)
    suggested_edit: Optional[str] = None


class AuthenticityReport(BaseModel):
    """AuthValidatorAgent output artifact"""
    story_id: str
    authenticity_score: int = Field(..., ge=0, le=100)
    claim_results: List[ClaimResult]
    requires_human_review: bool
    sensitive_cultural_flag: bool = False
    formula_used: str = "weighted(verified_count, conflict_count, source_quality)"
    agent_version: str
    created_at: str





# ===========================
# PackagerAgent Output
# ===========================

class PlatformOutput(BaseModel):
    title: str
    description: str
    tags: List[str]
    suggested_images: List[str] = Field(default_factory=list)


class ExportManifest(BaseModel):
    """PackagerAgent manifest artifact"""
    image_id: str
    bundle_uri: str
    platforms: Dict[str, PlatformOutput]
    auth_warning: Optional[str] = None
    created_at: str
    agent_version: str


# ===========================
# QAAgent Output
# ===========================

class QACheck(BaseModel):
    check_name: str
    status: Literal["PASS", "WARN", "FAIL"]
    details: str


class QAReport(BaseModel):
    """QAAgent output artifact"""
    image_id: str
    checks: List[QACheck]
    overall_status: Literal["PASS", "WARN", "FAIL", "HOLD"]
    screenshots_uri: Optional[str] = None
    remediation_steps: List[str] = Field(default_factory=list)
    created_at: str
    agent_version: str


# ===========================
# OrchestratorAgent Output
# ===========================

class AgentRun(BaseModel):
    agent_name: str
    status: AgentStatus
    start_time: str
    end_time: Optional[str] = None
    artifact_refs: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    retry_count: int = 0
    tokens_used: Optional[int] = None
    cost_estimate: Optional[float] = None


class HumanApproval(BaseModel):
    approver_id: str
    timestamp: str
    edits_uri: Optional[str] = None
    notes: str


class MissionAuditTrail(BaseModel):
    """OrchestratorAgent mission tracking artifact"""
    mission_id: str
    image_id: str
    start_time: str
    end_time: Optional[str] = None
    agents: List[AgentRun]
    human_approvals: List[HumanApproval] = Field(default_factory=list)
    final_bundle_uri: Optional[str] = None
    status: MissionStatus
    total_cost_estimate: Optional[float] = None
    created_at: str


# ===========================
# HITL (Human-in-the-Loop)
# ===========================

class HITLReviewItem(BaseModel):
    """Human review queue item"""
    mission_id: str
    image_id: str
    reason: str  # "low_authenticity", "conflicts", "sensitive_cultural_flag"
    authenticity_score: Optional[int] = None
    story_uri: str
    authenticity_report_uri: str
    pricing_uri: Optional[str] = None
    queued_at: str
    reviewed: bool = False
    reviewer_id: Optional[str] = None
    reviewed_at: Optional[str] = None


class HumanEditPatch(BaseModel):
    """Human edits tracking"""
    mission_id: str
    claim_edits: List[Dict[str, Any]] = Field(default_factory=list)
    pricing_edits: Optional[Dict[str, Any]] = None
    approver_id: str
    reason: str
    timestamp: str


# ===========================
# Utility Functions
# ===========================

def get_current_timestamp() -> str:
    """Return ISO 8601 timestamp with Z suffix"""
    return datetime.utcnow().isoformat() + "Z"


def validate_artifact(artifact_dict: Dict[str, Any], schema_class) -> bool:
    """Validate artifact against schema"""
    try:
        schema_class(**artifact_dict)
        return True
    except Exception:
        return False
