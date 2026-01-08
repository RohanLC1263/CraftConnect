import logging
from typing import List, Dict, Any
from app.schemas.listing_content import ListingContentDraft, ListingField
from app.schemas.marketplace_readiness import MarketplaceReadinessReport

# STRICT NON-AI FIELDS
NON_GENERATED_FIELDS = ["materials", "care_instructions", "pricing", "certifications"]

class ListingContentAssistant:
    """
    Helps artisans draft marketplace listings.
    Follows a STRICT policy of not generating sensitive content (Pricing, Materials, Care).
    Acts as a structure generator, not a content fabricator.
    """
    
    AGENT_VERSION = "1.0.0"

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def generate_draft(self, craft_identity: str, validated_story: str, readiness_report: MarketplaceReadinessReport) -> ListingContentDraft:
        self.logger.info(f"Generating Listing Draft for {craft_identity}")
        
        decision_trace = {}

        # 1. Title Generation (Template-based)
        title_text = f"Authentic {craft_identity.title()} Handcrafted Art - Traditional Heritage from India"
        title_field = ListingField(
            id="title",
            display_name="Product Title",
            content=title_text,
            source="ai_generated",
            rationale="Standardized format optimized for search visibility (Craft + Method + Origin).",
            non_ai_field=False
        )
        decision_trace["title"] = {"source": "template", "status": "generated"}

        # 2. Description Generation (Grounded)
        # We assume validated_story is already safe (checked by StoryGen). 
        # We wrap it to ensure it fits the 'Description' field context.
        desc_text = validated_story
        desc_field = ListingField(
            id="description",
            display_name="Product Description",
            content=desc_text,
            source="ai_generated",
            rationale="Derived from your verified story. Edit to add personal artisan details.",
            non_ai_field=False
        )
        decision_trace["description"] = {"source": "validated_story", "status": "reused"}

        # 3. Bullet Points (Extraction - Simplistic for Draft)
        bullets = []
        # Create standard structural bullets
        bullets.append(ListingField(
            id="bp_craft",
            display_name="Bullet Point 1",
            content=f"Generic: Authentic {craft_identity} craftsmanship",
            source="static_example",
            rationale="Highlight the craft identity first.",
            non_ai_field=False
        ))
        bullets.append(ListingField(
            id="bp_origin",
            display_name="Bullet Point 2",
            content="Generic: Handcrafted by traditional skilled artisans",
            source="static_example",
            rationale="Emphasize the handmade nature.",
            non_ai_field=False
        ))
        decision_trace["bullet_points"] = {"source": "static_templates", "count": 2}

        # 4. Materials (NON-AI STRICT)
        materials_field = ListingField(
            id="materials",
            display_name="Materials Used",
            content=None, # STRICTLY NONE
            source="user_required",
            rationale="Materials must be explicitly declared by the artisan to prevent allergic reactions and ensured compliance. AI cannot verify physical materials.",
            non_ai_field=True 
        )
        decision_trace["materials"] = {"status": "skipped", "reason": "NON_GENERATED_FIELD"}

        # 5. Care Instructions (NON-AI STRICT)
        care_field = ListingField(
            id="care_instructions",
            display_name="Care Instructions",
            content=None, # STRICTLY NONE
            source="user_required",
            rationale="Incorrect care advice leads to damaged returns. Only you know how to care for this specific item.",
            non_ai_field=True
        )
        decision_trace["care_instructions"] = {"status": "skipped", "reason": "NON_GENERATED_FIELD"}

        # 6. Artisan Attribution
        artisan_field = ListingField(
            id="artisan_attribution",
            display_name="Artisan / Brand Name",
            content=None,
            source="user_required",
            rationale="Building your personal brand is key to long-term success.",
            non_ai_field=False # Not strictly forbidden to generate if we knew names, but we stay safe for now.
        )
        
        # 7. Marketplace Hints (Metadata Only)
        hints = {
            "amazon": {
                "recommended_sections": ["title", "bullet_points", "description", "materials"],
                "notes": "Title max 200 chars. 5 Bullet points recommended."
            },
            "flipkart": {
                "recommended_sections": ["description", "specifications", "manufacturing_details"],
                "notes": "Manufacturing details are mandatory."
            }
        }

        # Construct Draft
        draft = ListingContentDraft(
            title=title_field,
            description=desc_field,
            bullet_points=bullets,
            materials=materials_field,
            care_instructions=care_field,
            artisan_attribution=artisan_field,
            marketplace_hints=hints,
            decision_trace=decision_trace
        )
        
        self.logger.info("Listing Draft Generated Successfully")
        return draft
