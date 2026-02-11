from typing import List, Dict, Any, Literal, Optional
from pydantic import BaseModel, Field

class ListingField(BaseModel):
    """
    Represents a single field in a product listing draft.
    Enforces strict distinction between AI-generated, User-required, and Static content.
    """
    id: str = Field(..., description="Unique identifier for the field")
    display_name: str = Field(..., description="Human-readable label")
    content: Optional[str] = Field(None, description="The actual text content. MUST be None for non_ai_fields.")
    source: Literal["ai_generated", "user_required", "static_example"] = Field(..., description="Origin of the content")
    editable: bool = Field(True, description="Whether the user can edit this field")
    rationale: str = Field(..., description="Explanation of why this field exists or why it is empty")
    non_ai_field: bool = Field(False, description="If True, AI generation is strictly forbidden")

class ListingContentDraft(BaseModel):
    """
    Complete draft of a marketplace listing.
    This is a structural scaffold, not a final published entity.
    """
    title: ListingField
    short_description: Optional[ListingField] = Field(None, description="A brief tagline (1-2 sentences)")
    description: ListingField
    bullet_points: List[ListingField]
    tags: List[str] = Field(default_factory=list, description="Search keywords")
    materials: ListingField = Field(..., description="Strictly user-required field")
    care_instructions: ListingField = Field(..., description="Strictly user-required field")
    artisan_attribution: ListingField
    marketplace_hints: Dict[str, Any] = Field(default_factory=dict, description="Platform-specific metadata (No logic)")
    decision_trace: Dict[str, Any] = Field(default_factory=dict, description="Hidden audit trail for debugging")
