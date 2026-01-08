import logging
import re
from typing import List, Dict, Any, Optional
from app.schemas.artisan_trust import (
    ArtisanTrustProfile, 
    TrustBadge, 
    ProfileSection, 
    MarketplaceFlag
)

# STRICT NON-AI FIELDS
NON_AI_FIELDS = [
    "artisan_name",
    "cooperative_name",
    "years_of_practice",
    "certifications",
    "pricing"
]

# DISALLOWED TERMS (Verification Hallucination Guards)
DISALLOWED_TERMS = [
    "verified", 
    "certified by", 
    "government approved", 
    "authentic guarantee"
]

# Hardcoded Metadata Database (Simulated for this implementation)
CRAFT_METADATA_DB = {
    "madhubani": {"region": "Mithila, Bihar", "gi_linked": True, "tradition": "Folk Art Form"},
    "blue pottery": {"region": "Jaipur, Rajasthan", "gi_linked": True, "tradition": "Ceramic"},
    "kantha": {"region": "Bengal", "gi_linked": True, "tradition": "Embroidery"},
}

class ArtisanTrustProfileAgent:
    """
    Deterministic trust metadata engine.
    Derives trust profiles from declared inputs and structural craft metadata.
    strictly Non-AI for identity claims.
    """
    
    AGENT_VERSION = "1.0.0"

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def analyze(self, craft_identity: str, artisan_inputs: Dict[str, Any] = {}) -> ArtisanTrustProfile:
        self.logger.info(f"Generating Trust Profile for {craft_identity}")
        
        # 1. Safety Checks (Disallowed Terms)
        self._check_safety(artisan_inputs)
        
        # 2. Determine Trust Level
        trust_level, trust_desc, trust_reason = self._determine_trust_level(craft_identity, artisan_inputs)
        
        # 3. Derive Badges (Deterministic)
        badges, badge_trace = self._derive_badges(craft_identity, artisan_inputs)
        
        # 4. Build Sections
        sections = self._build_profile_sections(craft_identity, artisan_inputs)
        
        # 5. Marketplace Flags
        flags, flag_trace = self._generate_flags(craft_identity, artisan_inputs, badges)
        
        # 6. Positive Signals
        signals = self._generate_signals(trust_level, badges)
        
        # 7. Decision Trace
        decision_trace = {
            "trust_level": {"level": trust_level, "reason": trust_reason},
            "badges": badge_trace,
            "flags": flag_trace,
            "non_ai_skipped": NON_AI_FIELDS,
            "inputs_provided": list(artisan_inputs.keys())
        }
        
        return ArtisanTrustProfile(
            trust_level=trust_level,
            trust_description=trust_desc,
            trust_badges=badges,
            profile_sections=sections,
            marketplace_flags=flags,
            positive_signals=signals,
            decision_trace=decision_trace
        )

    def _check_safety(self, inputs: Dict[str, Any]):
        """Scan inputs for prohibited verification language."""
        for key, val in inputs.items():
            if isinstance(val, str):
                for term in DISALLOWED_TERMS:
                    if term in val.lower():
                        self.logger.warning(f"SAFETY WARNING: Disallowed term '{term}' found in input '{key}'. Use neutral language.")

    def _determine_trust_level(self, craft_id: str, inputs: Dict[str, Any]):
        has_name = bool(inputs.get("artisan_name") or inputs.get("cooperative_name"))
        known_craft = craft_id.lower() in CRAFT_METADATA_DB
        
        if not known_craft:
            return "LOW", "Artisan profile incomplete", "Craft identity not found in metadata DB."
        
        if has_name:
            return "STRONG", "Well-described artisan profile", "Artisan/Cooperative identity explicitly provided."
        
        return "MEDIUM", "Craft identified, artisan details recommended", "Craft known, but artisan identity is anonymous."

    def _derive_badges(self, craft_id: str, inputs: Dict[str, Any]):
        badges = []
        trace = []
        meta = CRAFT_METADATA_DB.get(craft_id.lower())
        
        # Structural Badges (From DB)
        if meta and meta.get("gi_linked"):
            badges.append(TrustBadge(
                id="GI_LINKED_CRAFT",
                label="Regionally Protected Craft (GI)",
                description=f"This craft is geographically indicated to {meta['region']}.",
                confidence_type="structural"
            ))
            trace.append("Added GI_LINKED via metadata")
            
        if meta and meta.get("tradition"):
             badges.append(TrustBadge(
                id="TRADITIONAL_TECHNIQUE",
                label=f"Traditional {meta['tradition']}",
                description="Recognized traditional technique path.",
                confidence_type="structural"
            ))

        # Declared Badges
        years = inputs.get("years_of_practice", 0)
        try:
            years = int(years)
        except:
            years = 0
            
        if years >= 10:
            badges.append(TrustBadge(
                id="LONG_PRACTICE_DECLARED",
                label="Practicing for 10+ years (declared)",
                description="Artisan has self-declared over a decade of experience.",
                confidence_type="declared"
            ))
            trace.append(f"Added LONG_PRACTICE (Years={years})")
            
        return badges, trace

    def _build_profile_sections(self, craft_id: str, inputs: Dict[str, Any]):
        sections = []
        meta = CRAFT_METADATA_DB.get(craft_id.lower(), {})
        
        # 1. Artisan Identity (Required)
        name = inputs.get("artisan_name") or inputs.get("cooperative_name")
        sections.append(ProfileSection(
            id="artisan_identity",
            title="About the Artisan",
            content=name,
            source="user_required",
            rationale="Buyers connect with people, not just products. Your name builds your brand.",
            non_ai_field=True
        ))
        
        # 2. Region (Derived)
        region = meta.get("region")
        sections.append(ProfileSection(
            id="craft_region",
            title="Region & Heritage",
            content=region if region else None,
            source="derived" if region else "user_required",
            rationale="Provenance is a key driver of value for handmade goods.",
            non_ai_field=False
        ))
        
        # 3. Certifications (Empty, User Required)
        sections.append(ProfileSection(
            id="certifications",
            title="Certifications & Awards",
            content=None,
            source="user_required",
            rationale="Upload official documents to unlock 'Verified' badges on marketplaces.",
            non_ai_field=True
        ))
        
        return sections

    def _generate_flags(self, craft_id: str, inputs: Dict[str, Any], badges: List[TrustBadge]):
        flags = []
        trace = []
        
        is_gi_linked = any(b.id == "GI_LINKED_CRAFT" for b in badges)
        is_gi_user = inputs.get("gi_authorized_user") is True
        
        if is_gi_linked and not is_gi_user:
            flags.append(MarketplaceFlag(
                marketplace="amazon",
                flag_type="compliance_gap",
                message="This craft is GI protected. Registering as an Authorized User is recommended for enforcement.",
                severity="advisory"
            ))
            trace.append("Flagged GI Authorization Gap")
            
        return flags, trace

    def _generate_signals(self, trust_level: str, badges: List[TrustBadge]):
        signals = []
        if trust_level == "STRONG":
            signals.append("✔ Strong artisan identity established")
        if any(b.id == "GI_LINKED_CRAFT" for b in badges):
            signals.append("✔ Connected to a protected craft heritage")
        if any(b.id == "LONG_PRACTICE_DECLARED" for b in badges):
            signals.append("✔ Extensive experience declared")
        return signals
