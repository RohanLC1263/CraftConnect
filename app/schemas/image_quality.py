from typing import List, Dict, Any, Literal, Optional
from pydantic import BaseModel, Field

class ImageCheckResult(BaseModel):
    """
    Individual check result for image quality analysis.
    """
    id: str = Field(..., description="Unique identifier for the check (e.g., 'RES_CHECK')")
    display_name: str = Field(..., description="Human-readable name of the check")
    status: Literal["pass", "needs_attention", "recommended"] = Field(..., description="Outcome of the check")
    severity: Literal["blocking", "advisory"] = Field(..., description="Impact on readiness")
    rationale: str = Field(..., description="Why this check matters")
    impact_type: Literal["trust", "visibility", "conversion", "returns"] = Field(..., description="Business impact category")
    fix_suggestion: str = Field(..., description="Actionable advice to fix existing issues")
    applicable_marketplaces: List[str] = Field(default_factory=list, description="Marketplaces that enforce this rule")
    decision_trace: Dict[str, Any] = Field(default_factory=dict, description="Machine-readable audit data")

class ImageQualityReport(BaseModel):
    """
    Aggregated report of all image quality checks.
    """
    overall_readiness: Literal["ready", "almost_ready", "needs_improvement"]
    summary: str = Field(..., description="Friendly, encouraging summary of the analysis")
    checks: List[ImageCheckResult]
    image_role_recommendations: List[str] = Field(default_factory=list, description="Suggestions for types of images to upload next")
    positive_signals: List[str] = Field(default_factory=list, description="List of things the artisan did well")
    decision_trace: Dict[str, Any] = Field(default_factory=dict, description="Hidden debug artifact for the full run")
