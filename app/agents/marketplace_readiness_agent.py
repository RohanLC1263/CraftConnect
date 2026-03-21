from typing import List, Dict, Any, Literal
import logging
from app.schemas.marketplace_readiness import (
    MarketplaceReadinessInput, 
    MarketplaceReadinessReport, 
    ReadinessChecklistItem
)

# Deterministic Rules Configuration
GI_PROTECTED_STYLES = [
    "MADHUBANI", "KANGRA", "TANJORE", "WARLI", "PHULKARI", 
    "CHIKANKARI", "BLUE_POTTERY", "DHOKRA"
]

# Task 5: Explicit Non-AI Governance
NON_GENERATED_FIELDS = [
    "care_instructions", 
    "materials", 
    "pricing", 
    "certifications"
]

class MarketplaceReadinessAgent:
    """
    Evaluates if a craft product is ready for online marketplaces.
    Hardened for trust, explainability, and artisan-friendly UX.
    """
    
    AGENT_VERSION = "1.1.0"

    def __init__(self, logger: logging.Logger):
        self.logger = logger
        # Import internally to avoid circular imports
        from app.llm_backends import LLMRouter
        self.llm_router = LLMRouter()

    async def run(self, input_data: MarketplaceReadinessInput) -> MarketplaceReadinessReport:
        # ... run method implementation ...
        self.logger.info("Starting Marketplace Readiness Analysis (Hardened Mode)")

        # 1. Eligibility Analysis
        eligibility = self._analyze_eligibility(input_data)
        
        # 2. Checklist Generation (Enriched)
        checklist = await self._generate_checklist(input_data)
        
        # ... rest of run method ...
        metadata_mapping = self._map_metadata(input_data)
        readiness_level = self._compute_readiness(checklist, eligibility["status"])
        readiness_desc = self._get_readiness_description(readiness_level)
        positive_signals = self._generate_positive_signals(checklist, eligibility["status"])
        decision_trace = self._generate_decision_trace(checklist)
        next_steps = self._generate_next_steps(checklist, eligibility["status"])
        
        report = MarketplaceReadinessReport(
            eligibility_summary=eligibility,
            readiness_level=readiness_level,
            readiness_description=readiness_desc,
            checklist=checklist,
            suggested_next_steps=next_steps,
            positive_signals=positive_signals,
            metadata_mapping=metadata_mapping,
            decision_trace=decision_trace,
            assumptions_and_limits=[
                "Assessment is based on provided image and classification data only.",
                "Compliance with specific platform policies (Amazon/Flipkart) requires manual verification.",
                "Tax and legal requirements (GST, PAN) are not assessed."
            ],
            agent_version=self.AGENT_VERSION
        )
        
        self.logger.info(f"Marketplace Readiness Completed: {readiness_level} ({readiness_desc})")
        return report

    def _analyze_eligibility(self, input_data: MarketplaceReadinessInput) -> Dict[str, Any]:
        """Determine if the craft is generally eligible for online sale."""
        reasons = []
        status = "eligible"

        if input_data.confidence_score < 0.8:
            status = "requires_manual_review"
            reasons.append(f"Classification confidence low ({input_data.confidence_score:.2f}). Manual verification required.")

        craft_upper = input_data.craft_identity.upper()
        if craft_upper in GI_PROTECTED_STYLES:
            reasons.append(f"'{craft_upper}' is a GI Protected craft. Ensure you have 'Authorized User' certification.")
            if status == "eligible":
                status = "conditionally_eligible"

        if not input_data.validated_story or len(input_data.validated_story) < 50:
             status = "not_ready"
             reasons.append("Product story is missing or too short. Description is required for listing.")

        return {
            "status": status,
            "reasoning": reasons
        }

    async def _generate_checklist(self, input_data: MarketplaceReadinessInput) -> List[ReadinessChecklistItem]:
        """Generate deterministic readiness checklist with rationale and impact."""
        checklist = []
        
        # 1. Product Imagery
        img_status = "complete"
        img_fix = ""
        
        if input_data.image_metadata.count < 3:
            img_status = "partial" if input_data.image_metadata.count >= 1 else "needs_input"
            img_fix = f"Upload at least {3 - input_data.image_metadata.count} more images. Include close-ups."
        
        checklist.append(ReadinessChecklistItem(
            id="img_quality",
            item="Product Imagery",
            status=img_status,
            display_name="Product Photos",
            severity="blocking",
            rationale="Marketplaces require multiple angles (Front, Back, Detail) to reduce returns.",
            impact_type="returns_prevention",
            how_to_fix=img_fix or "Images look good. Ensure high resolution.",
            applicable_marketplaces=["amazon", "flipkart"],
            non_ai_field=False
        ))

        # 2. Description / Story (Enriched Fix)
        desc_status = "complete" if input_data.validated_story and len(input_data.validated_story) > 100 else "partial"
        
        fix_advice = "Expand the generated story with personal artisan details."
        if desc_status == "partial":
            # Quick LLM check for missing aspects
            prompt = (
                f"Analyze this story: {input_data.validated_story}\n"
                "What ONE key selling point is missing compared to a great Amazon listing? (e.g. Dimensions, Care, Origin). Keep it under 10 words."
            )
            specific_gap = await self._quick_llm(prompt)
            if specific_gap:
                fix_advice = f"Add details about: {specific_gap}"

        checklist.append(ReadinessChecklistItem(
            id="desc_completeness",
            item="Product Description",
            status=desc_status,
            display_name="Story & Description",
            severity="advisory",
            rationale="Compelling stories justify premium pricing and connect with buyers.",
            impact_type="conversion_rate",
            how_to_fix=fix_advice,
            applicable_marketplaces=["amazon", "flipkart", "etsy"],
            non_ai_field=False
        ))

        # 3. Material Disclosure (Hybrid Check)
        story_lower = input_data.validated_story.lower()
        has_material = any(m in story_lower for m in ["cotton", "silk", "wood", "clay", "metal", "paint", "paper"])
        
        checklist.append(ReadinessChecklistItem(
            id="material_disclosure",
            item="Material Disclosure",
            status="complete" if has_material else "partial",
            display_name="Materials List",
            severity="blocking",
            rationale="Mandatory field for safety and quality assurance.",
            impact_type="compliance",
            how_to_fix="Explicitly list base materials (e.g., '100% Cotton') in your listing.",
            applicable_marketplaces=["amazon", "flipkart"],
            non_ai_field=True 
        ))

        # ... care_instructions and artisan_attribution ...
        # (Use existing logic or minimal changes for brevity)
        self.logger.info(f"Skipping AI generation for 'care_instructions' (Non-AI Governance)")
        checklist.append(ReadinessChecklistItem(
            id="care_instructions",
            item="Care Instructions",
            status="needs_input", 
            display_name="Care Guide",
            severity="blocking",
            rationale="Crucial for customer satisfaction and avoiding damage returns.",
            impact_type="returns_prevention",
            how_to_fix="Add specific care guide (e.g., 'Dry Clean Only').",
            applicable_marketplaces=["amazon", "flipkart", "myntra"],
            non_ai_field=True
        ))
        
        checklist.append(ReadinessChecklistItem(
            id="artisan_attribution",
            item="Artisan/Brand Attribution",
            status="partial",
            display_name="Artisan Credit",
            severity="advisory",
            rationale="Builds trust and provenance for handmade goods.",
            impact_type="authenticity_trust",
            how_to_fix="Include the name of the master artisan or community.",
            applicable_marketplaces=["amazon", "ondc"],
            non_ai_field=False
        ))

        return checklist

    async def _quick_llm(self, prompt: str) -> str:
        try:
            resp, _, _ = await self.llm_router.generate_with_fallback(prompt, max_tokens=30, temperature=0.3)
            if resp.get("status") == "SUCCESS":
                return resp.get("text", "").strip().replace('"', '')
        except Exception:
            pass
        return ""

    def _map_metadata(self, input_data: MarketplaceReadinessInput) -> Dict[str, Any]:
        """Map internal data to generic marketplace fields."""
        craft = input_data.craft_identity.title()
        return {
            "suggested_title": f"Authentic {craft} Handcrafted Decor - Traditional Heritage",
            "bullet_points": [
                f"Authentic {craft} craftsmanship",
                "Handmade by traditional artisans",
                "Features verified cultural motifs"
            ],
            "description_source": "Validated Story Generation Agent",
            "keywords": [craft, "Handmade", "Indian Art", "Traditional"],
            "compliance_tags": ["Handmade", "Artisan"]
        }

    def _compute_readiness(self, checklist: List[ReadinessChecklistItem], eligibility_status: str) -> str:
        """Compute qualitative readiness level."""
        if eligibility_status == "not_ready":
            return "LOW"
            
        missing_critical = len([i for i in checklist if i.status == "needs_input" and i.severity == "blocking"])
        partial_items = len([i for i in checklist if i.status == "partial"])
        
        if missing_critical == 0 and partial_items <= 1:
            return "HIGH"
        elif missing_critical <= 1:
            return "MEDIUM"
        else:
            return "LOW"

    def _get_readiness_description(self, level: str) -> str:
        """Task 2: Soft human-readable language."""
        if level == "HIGH":
            return "Ready to Draft"
        elif level == "MEDIUM":
            return "Almost Ready"
        else:
            return "Needs Attention"

    def _generate_positive_signals(self, checklist: List[ReadinessChecklistItem], eligibility_status: str) -> List[str]:
        """Task 8: Positive Reinforcement Signals."""
        signals = []
        if eligibility_status == "eligible":
            signals.append("Craft identity verified for general marketplace listing")
        
        for item in checklist:
            if item.status == "complete":
                signals.append(f"[+] {item.item} meets expectations")
                
        return signals

    def _generate_decision_trace(self, checklist: List[ReadinessChecklistItem]) -> Dict[str, Any]:
        """Task 6: Machine-readable explainability artifact."""
        trace = {}
        for item in checklist:
            trace[item.id] = {
                "status": item.status,
                "rule_triggered": "MANUAL_INPUT_REQUIRED" if item.non_ai_field and item.status == "needs_input" else "RULE_EVAL",
                "severity": item.severity,
                "confidence": "high" # Deterministic rules are high confidence
            }
        return trace

    def _generate_next_steps(self, checklist: List[ReadinessChecklistItem], eligibility_status: str) -> List[str]:
        steps = []
        if eligibility_status == "requires_manual_review":
            steps.append("Verify craft authenticity manually.")
        
        # Prioritize blocking issues
        blocking = [i for i in checklist if i.status != "complete" and i.severity == "blocking"]
        advisory = [i for i in checklist if i.status != "complete" and i.severity == "advisory"]
        
        for item in blocking:
            steps.append(f"{item.display_name}: {item.how_to_fix}")
            
        for item in advisory:
            steps.append(f"{item.display_name} (Optional): {item.how_to_fix}")

        if not steps:
            steps.append("All checks passed! Start drafting your listing.")
            
        return steps[:5]
