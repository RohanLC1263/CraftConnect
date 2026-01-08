from typing import List, Dict, Any, Literal, Optional
from pydantic import BaseModel, Field

# ===========================
# Input Contract
# ===========================

class ImageMetadata(BaseModel):
    """Metadata about the product images available"""
    count: int
    resolutions: List[tuple] = Field(default_factory=list, description="List of (width, height) tuples")
    average_aspect_ratio: float = 0.0
    has_white_background: str = "unknown" # yes, no, partial, unknown

class MarketplaceReadinessInput(BaseModel):
    """Strict input contract for Marketplace Readiness Agent"""
    craft_identity: str
    confidence_score: float
    validated_story: str
    citations_used: List[str]
    retrievals: List[Dict[str, Any]] = Field(default_factory=list, description="List of retrieval dictionaries or objects")
    image_metadata: ImageMetadata
    
# ===========================
# Output Contract
# ===========================

class ReadinessChecklistItem(BaseModel):
    """Individual readiness verification item with detailed explainability"""
    id: str = Field(..., description="Unique immutable identifier for this check")
    item: str = Field(..., description="Internal Item Name")
    display_name: str = Field(..., description="Human-readable display name")
    status: Literal["needs_input", "partial", "complete"] = Field(..., description="Softened status language")
    severity: Literal["blocking", "advisory"] = Field(default="advisory")
    why_it_matters: str = Field(..., description="Plain English rationale") # Renamed from rationale for backward compat or new field? Plan said 'rationale'. User asked for 'rationale' but existing code uses 'why_it_matters'. I will keep why_it_matters to minimize frontend friction but add rationale alias if needed. Plan said 'rationale'. User request said 'Add rationale'. I'll add 'rationale' as a field and keep 'why_it_matters' or alias it. Let's stick to the user request 'Add rationale' but I'll map it to 'why_it_matters' or replace it? The user request said "Extend... to include rationale". I will replace 'why_it_matters' with 'rationale' to be cleaner, OR keep 'why_it_matters' as the field name for rationale. Let's use 'rationale' as the field name to match the spec exactly.")
    rationale: str = Field(..., description="Why marketplaces require this (User facing)")
    impact_type: str = Field(..., description="e.g. 'returns', 'rejection_risk', 'trust'")
    how_to_fix: str
    applicable_marketplaces: List[str] = Field(default_factory=list, description="e.g. ['amazon', 'flipkart']")
    non_ai_field: bool = Field(default=False, description="If True, AI validation/generation is strictly disabled")

class MarketplaceReadinessReport(BaseModel):
    """Final Output Report with improved UX signals"""
    eligibility_summary: Dict[str, Any] = Field(description="Status and reasoning")
    readiness_level: Literal["LOW", "MEDIUM", "HIGH"]
    readiness_description: str = Field(..., description="Soft, human-friendly summary of readiness")
    checklist: List[ReadinessChecklistItem]
    suggested_next_steps: List[str]
    positive_signals: List[str] = Field(default_factory=list, description="Affirmative reinforcement of what is done well")
    metadata_mapping: Dict[str, Any] = Field(default_factory=dict, description="Generic mapped metadata for preview")
    decision_trace: Dict[str, Any] = Field(default_factory=dict, description="Hidden machine-readable audit trace")
    assumptions_and_limits: List[str]
    agent_version: str = "1.1.0"
