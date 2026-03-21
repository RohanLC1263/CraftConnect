"""
MarketIntelligenceAgent - Experimental, Non-Authoritative Market Sandbox

PATH 3 IMPLEMENTATION:
- Strictly separate from Heritage/Cultural outputs.
- Returns "MarketSnapshot" with mandatory disclaimers.
- BLOCKS output if confidence < 0.60.
- Does NOT claim to recommend prices, only reports "observed ranges".
"""

import logging
import json
from typing import Dict, Any, Tuple, Optional, List
from pathlib import Path

from app.agents.base_agent import BaseAgent
from app.agents.schemas import (
    MarketSnapshot, MarketPriceRange, get_current_timestamp
)

logger = logging.getLogger(__name__)


class MarketIntelligenceAgent(BaseAgent):
    """
    MarketIntelligenceAgent - Sandboxed Market Analysis.
    
    CRITICAL RULES:
    1. Status is always EXPERIMENTAL or INSUFFICIENT_DATA.
    2. Confidence < 0.60 triggers hard block.
    3. Output must contain mandatory disclaimer.
    """
    
    AGENT_NAME = "MarketIntelligenceAgent"
    AGENT_VERSION = "v0.9.sandbox"
    
    # Mandatory Disclaimer (Immutable)
    DISCLAIMER_TEXT = (
        "This information is derived from publicly visible listings and reports. "
        "Market prices vary significantly by region, medium, size, and authenticity. "
        "This is NOT a valuation, recommendation, or authoritative pricing source."
    )
    
    # Base ranges for demo (using simplified logic for now)
    BASE_RANGES = {
        "beginner": (500, 1500),
        "intermediate": (1200, 3500),
        "expert": (3000, 10000)
    }

    def __init__(self, market_cache_path: str = "data/market_cache", **kwargs):
        super().__init__(**kwargs)
        self.market_cache_path = Path(market_cache_path)
        self.market_cache_path.mkdir(parents=True, exist_ok=True)
        self.logger.info(f"{self.AGENT_NAME} initialized (Sandboxed)")
    
    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
    
    def validate_inputs(self, inputs: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate MarketInputs"""
        is_valid, error_msg = super().validate_inputs(inputs)
        if not is_valid:
            return is_valid, error_msg
        
        if "vision_output_uri" not in inputs:
            return False, "Missing required field: vision_output_uri"
        
        return True, None
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute experimental market analysis.
        Returns MarketSnapshot URI.
        """
        mission_id = inputs["mission_id"]
        image_id = inputs["image_id"]
        vision_output_uri = inputs["vision_output_uri"]
        quality_estimate = inputs.get("quality_estimate", "intermediate")
        
        # Load classification data
        with open(vision_output_uri, "r", encoding="utf-8") as f:
            vision_output = json.load(f)
        
        # Issue 17: Support both orchestrator format (predicted_class) and legacy format (predictions)
        craft_type = vision_output.get("predicted_class")
        if not craft_type:
            # Fallback to legacy format
            predictions = vision_output.get("predictions", [{}])
            craft_type = predictions[0].get("label", "unknown") if predictions else "unknown"
        
        self.logger.info(f"Analyzing market for {craft_type} (Experimental)")
        
        # 1. Calculate Confidence
        confidence, reasons = self._calculate_confidence(vision_output, quality_estimate)
        
        # 2. Safety Gate (Blocking)
        if confidence < 0.60:
            self.logger.warning(f"Market confidence {confidence:.2f} too low. Blocking output.")
            return self._create_blocked_response(mission_id, confidence, reasons)
            
        # 3. Generate Snapshot (if allowed)
        snapshot = self._generate_snapshot(
            mission_id, image_id, craft_type, quality_estimate, confidence, reasons
        )
        
        # Save Artifact
        snapshot_uri = self.create_artifact(
            mission_id=mission_id,
            artifact_name="market_snapshot.json",
            data=snapshot.dict(),
            validate=True
        )
        
        return {
            "market_snapshot_uri": str(snapshot_uri),
            "status": snapshot.status,
            "confidence": snapshot.confidence
        }

    def _calculate_confidence(self, vision_output: Dict[str, Any], quality: str) -> Tuple[float, List[str]]:
        """
        Calculate confidence score (0.0 - 1.0).
        Penalties applied for missing inputs.
        """
        score = 1.0
        reasons = []
        
        # Factor 1: Classification Confidence
        vision_conf = vision_output.get("predictions", [{}])[0].get("confidence", 0.0)
        if vision_conf < 0.7:
            score -= 0.2
            reasons.append("Low visual classification confidence")
            
        # Factor 2: Missing Dimensions/Weight (Critical for Path 3)
        # Since we haven't implemented physical input form yet, we assume it's missing for now
        # Effectively capping confidence at 0.8 maximum until later hardening.
        # But per user instruction DO NOT OPTIMIZE, just SAFETY.
        # So we treat "unknown size" as a major volatility factor.
        score -= 0.25 
        reasons.append("Missing physical dimensions/weight")
        
        # Factor 3: Material Ambiguity
        materials = vision_output.get("materials", [])
        if not materials:
            score -= 0.15
            reasons.append("Unidentified materials")
            
        return max(0.0, score), reasons

    def _generate_snapshot(
        self, 
        mission_id: str, 
        image_id: str,
        craft_type: str, 
        quality: str,
        confidence: float,
        reasons: List[str]
    ) -> MarketSnapshot:
        """Generate the Experimental Market Snapshot"""
        
        # Base Range Logic (Simplified for Sandbox)
        base_min, base_max = self.BASE_RANGES.get(quality, (0, 0))
        
        # Apply Volatility Multipliers (Wide ranges for safety)
        # "I don't know" -> Wider range
        volatility = "MEDIUM"
        if confidence < 0.75:
            volatility = "HIGH"
            base_min = int(base_min * 0.8)
            base_max = int(base_max * 1.5) # Expand upper bound for uncertainty
            
        insights = [
            f"Based on visual similarity to '{quality}' quality '{craft_type}'.",
            "Price range expanded due to lack of physical verification."
        ] + reasons

        return MarketSnapshot(
            status="EXPERIMENTAL",
            confidence=round(confidence, 2),
            volatility=volatility,
            last_updated=get_current_timestamp().split("T")[0],
            sources_used=["internal_benchmark_v1"],
            excluded_sources=["live_auction_data"], # Explicitly excluded
            price_range=MarketPriceRange(
                min=base_min,
                max=base_max,
                currency="INR"
            ),
            insights=insights,
            disclaimer=self.DISCLAIMER_TEXT,
            allowed_for_decision_making=False,
            agent_version=self.AGENT_VERSION,
            created_at=get_current_timestamp()
        )

    def _create_blocked_response(
        self, 
        mission_id: str, 
        confidence: float, 
        reasons: List[str]
    ) -> Dict[str, Any]:
        """Return the Blocked/Insufficient Data response"""
        
        snapshot = MarketSnapshot(
            status="INSUFFICIENT_DATA",
            confidence=round(confidence, 2),
            volatility="HIGH",
            last_updated=get_current_timestamp().split("T")[0],
            price_range=MarketPriceRange(min=None, max=None),
            insights=["Market data is too noisy or inconsistent for reliable insight."] + reasons,
            disclaimer=self.DISCLAIMER_TEXT,
            allowed_for_decision_making=False,
            agent_version=self.AGENT_VERSION,
            created_at=get_current_timestamp()
        )
        
        # We create the artifact even for blocked, so UI can show "Why blocked"
        uri = self.create_artifact(
            mission_id=mission_id,
            artifact_name="market_snapshot.json",
            data=snapshot.dict(),
            validate=True
        )
        
        return {
            "market_snapshot_uri": str(uri),
            "status": "INSUFFICIENT_DATA",
            "confidence": confidence
        }
