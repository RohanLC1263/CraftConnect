from typing import List, Dict, Any, Literal, Optional
from pydantic import BaseModel, Field

class TrustBadge(BaseModel):
    """
    Informational badges derived from metadata or declared inputs.
    NOT verification.
    """
    id: str = Field(..., description="Unique badge ID (e.g., 'GI_LINKED')")
    label: str = Field(..., description="Display label")
    description: str = Field(..., description="Tooltip or short explanation")
    confidence_type: Literal["structural", "declared", "inferred"] = Field(..., description="Source of the badge")

class ProfileSection(BaseModel):
    """
    A structured section of the artisan's profile.
    """
    id: str = Field(..., description="Section ID")
    title: str = Field(..., description="Display title")
    content: Optional[str] = Field(None, description="The content text (None if empty/user-required)")
    source: Literal["user_required", "derived", "static", "hybrid"] = Field(..., description="Where this content comes from")
    rationale: str = Field(..., description="Why this section is important")
    non_ai_field: bool = Field(False, description="If True, AI generation is strictly forbidden")

class MarketplaceFlag(BaseModel):
    """
    Advisory flags for specific marketplaces.
    """
    marketplace: str = Field(..., description="Target marketplace (e.g., 'amazon')")
    flag_type: str = Field(..., description="Type of flag (e.g., 'compliance_gap')")
    message: str = Field(..., description="Advisory message for the artisan")
    severity: Literal["info", "advisory"] = Field(default="advisory", description="Severity level")

class ArtisanTrustProfile(BaseModel):
    """
    The complete trust profile output.
    """
    trust_level: Literal["LOW", "MEDIUM", "STRONG"] = Field(..., description="Internal confidence classification")
    trust_description: str = Field(..., description="Human-facing trust summary")
    trust_badges: List[TrustBadge] = Field(default_factory=list, description="List of earned badges")
    profile_sections: List[ProfileSection] = Field(default_factory=list, description="Structured profile data")
    marketplace_flags: List[MarketplaceFlag] = Field(default_factory=list, description="Advisory notifications")
    positive_signals: List[str] = Field(default_factory=list, description="Encouraging feedback signals")
    decision_trace: Dict[str, Any] = Field(default_factory=dict, description="Hidden audit trail")
