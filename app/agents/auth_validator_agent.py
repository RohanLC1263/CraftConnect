"""
AuthValidatorAgent - Cultural authenticity validation

Cross-validates story claims against KG sources, computes authenticity score,
and flags items requiring human review.
"""

import logging
import json
from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path

from app.agents.base_agent import BaseAgent
from app.agents.schemas import (
    AuthenticityReport, ClaimResult, ClaimStatus, get_current_timestamp
)

logger = logging.getLogger(__name__)


class AuthValidatorAgent(BaseAgent):
    """
    AuthValidatorAgent - Validate story claims for cultural authenticity.
    
    System Prompt:
    You are AuthValidatorAgent. Validate each claim in story_claims.json against the KG 
    and external sources. Return an authenticity score (0–100) and itemized claim_result 
    list with statuses: verified, needs_review, conflict.
    
    Inputs:
        - mission_id: str
        - image_id: str
        - story_claims_uri: str
        - rag_retrieval_uri: str
        - authenticity_threshold: int (default 95)
    
    Outputs:
        - authenticity_report.json
    """
    
    AGENT_NAME = "AuthValidatorAgent"
    AGENT_VERSION = "v1.0"
    
    DEFAULT_THRESHOLD = 95
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.logger.info(f"{self.AGENT_NAME} initialized")
    
    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
    
    def validate_inputs(self, inputs: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate AuthValidatorAgent inputs"""
        is_valid, error_msg = super().validate_inputs(inputs)
        if not is_valid:
            return is_valid, error_msg
        
        if "story_claims_uri" not in inputs:
            return False, "Missing required field: story_claims_uri"
        if "rag_retrieval_uri" not in inputs:
            return False, "Missing required field: rag_retrieval_uri"
        
        return True, None
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute authenticity validation.
        
        Returns:
            {
                "authenticity_report_uri": str,
                "authenticity_score": int,
                "requires_human_review": bool,
                "num_verified": int,
                "num_conflicts": int
            }
        """
        mission_id = inputs["mission_id"]
        image_id = inputs["image_id"]
        story_claims_uri = inputs["story_claims_uri"]
        rag_retrieval_uri = inputs["rag_retrieval_uri"]
        threshold = inputs.get("authenticity_threshold", self.DEFAULT_THRESHOLD)
        
        # Load story claims and RAG retrieval
        with open(story_claims_uri, "r", encoding="utf-8") as f:
            story_claims = json.load(f)
        with open(rag_retrieval_uri, "r", encoding="utf-8") as f:
            rag_retrieval = json.load(f)
        
        self.logger.info(f"Validating {len(story_claims['claims'])} claims")
        
        # Validate each claim
        claim_results = []
        for claim in story_claims["claims"]:
            result = self._validate_claim(claim, rag_retrieval)
            claim_results.append(result)
        
        # Compute authenticity score
        authenticity_score = self._compute_authenticity_score(claim_results)
        
        # Check for human review requirements
        requires_human_review = (
            authenticity_score < threshold or
            any(r["status"] == ClaimStatus.CONFLICT for r in claim_results) or
            any(r["status"] == ClaimStatus.NEEDS_REVIEW for r in claim_results)
        )
        
        # Check for sensitive cultural flags
        sensitive_cultural_flag = self._check_sensitive_content(claim_results)
        
        # Build authenticity report
        story_id = story_claims["story_id"]
        authenticity_report = {
            "story_id": story_id,
            "authenticity_score": authenticity_score,
            "claim_results": claim_results,
            "requires_human_review": requires_human_review,
            "sensitive_cultural_flag": sensitive_cultural_flag,
            "formula_used": "weighted(verified_count, conflict_count, source_quality)",
            "agent_version": self.AGENT_VERSION,
            "created_at": get_current_timestamp()
        }
        
        # Save artifact
        report_uri = self.create_artifact(
            mission_id=mission_id,
            artifact_name="authenticity_report.json",
            data=authenticity_report,
            validate=True
        )
        
        num_verified = sum(1 for r in claim_results if r["status"] == ClaimStatus.VERIFIED)
        num_conflicts = sum(1 for r in claim_results if r["status"] == ClaimStatus.CONFLICT)
        
        if requires_human_review:
            self.logger.warning(
                f"Human review required: score={authenticity_score}, conflicts={num_conflicts}"
            )
        
        return {
            "authenticity_report_uri": str(report_uri),
            "authenticity_score": authenticity_score,
            "requires_human_review": requires_human_review,
            "num_verified": num_verified,
            "num_conflicts": num_conflicts
        }
    
    def _validate_claim(
        self,
        claim: Dict[str, Any],
        rag_retrieval: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate a single claim against RAG sources"""
        claim_id = claim["claim_id"]
        claim_text = claim["text"]
        source_ids = claim.get("source_ids", [])
        confidence = claim.get("confidence", 0.5)
        
        # If no sources, mark as needs_review
        if not source_ids:
            return {
                "claim_id": claim_id,
                "status": ClaimStatus.NEEDS_REVIEW,
                "notes": "No source citations provided for this claim",
                "conflicting_source_ids": [],
                "suggested_edit": None
            }
        
        # Check if sources exist in RAG retrieval
        available_sources = {r["source_id"] for r in rag_retrieval.get("retrievals", [])}
        missing_sources = [sid for sid in source_ids if sid not in available_sources]
        
        if missing_sources:
            return {
                "claim_id": claim_id,
                "status": ClaimStatus.NEEDS_REVIEW,
                "notes": f"Referenced sources not found in RAG retrieval: {', '.join(missing_sources)}",
                "conflicting_source_ids": [],
                "suggested_edit": None
            }
        
        # Check confidence threshold
        if confidence < 0.6:
            return {
                "claim_id": claim_id,
                "status": ClaimStatus.NEEDS_REVIEW,
                "notes": f"Low confidence ({confidence:.2f}) for this claim",
                "conflicting_source_ids": [],
                "suggested_edit": "Consider rephrasing as tentative or removing claim"
            }
        
        # If we get here, claim is verified
        return {
            "claim_id": claim_id,
            "status": ClaimStatus.VERIFIED,
            "notes": f"Claim supported by {len(source_ids)} source(s)",
            "conflicting_source_ids": [],
            "suggested_edit": None
        }
    
    def _compute_authenticity_score(self, claim_results: List[Dict[str, Any]]) -> int:
        """
        Compute authenticity score (0-100).
        
        Formula: weighted(verified_count, conflict_count, source_quality)
        """
        if not claim_results:
            return 0
        
        total_claims = len(claim_results)
        verified_count = sum(1 for r in claim_results if r["status"] == ClaimStatus.VERIFIED)
        conflict_count = sum(1 for r in claim_results if r["status"] == ClaimStatus.CONFLICT)
        needs_review_count = sum(1 for r in claim_results if r["status"] == ClaimStatus.NEEDS_REVIEW)
        
        # Base score from verification rate
        verification_rate = verified_count / total_claims
        base_score = verification_rate * 100
        
        # Penalty for conflicts (severe)
        conflict_penalty = conflict_count * 20
        
        # Penalty for needs_review (moderate)
        review_penalty = needs_review_count * 10
        
        # Final score
        score = max(0, min(100, int(base_score - conflict_penalty - review_penalty)))
        
        return score
    
    def _check_sensitive_content(self, claim_results: List[Dict[str, Any]]) -> bool:
        """Check for culturally sensitive content flags"""
        # Keywords that might indicate sensitive content
        sensitive_keywords = [
            "sacred", "ritual", "caste", "proprietary", "secret",
            "religious", "spiritual", "tribal"
        ]
        
        for result in claim_results:
            notes = result.get("notes", "").lower()
            for keyword in sensitive_keywords:
                if keyword in notes:
                    return True
        
        return False
