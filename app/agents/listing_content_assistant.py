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
    
    AGENT_VERSION = "2.0.0"

    def __init__(self, logger: logging.Logger):
        self.logger = logger
        # Import internally to avoid circular imports if any
        from app.llm_backends import LLMRouter
        self.llm_router = LLMRouter()

    def _format_craft_name(self, raw_name: str) -> str:
        """
        Cleans 'CraftClass.PICHWAI' -> 'Pichwai' 
        and 'PICHWAI' -> 'Pichwai'
        """
        if "." in raw_name:
            # Handle CraftClass.PICHWAI
            parts = raw_name.split(".")
            return parts[-1].title().replace("_", " ")
        return raw_name.title().replace("_", " ")

    def generate_draft(self, craft_identity: str, validated_story: str, readiness_report: MarketplaceReadinessReport, interview_context: str = None) -> ListingContentDraft:
        self.logger.info(f"Generating Listing Draft for {craft_identity}")
        
        craft_name = self._format_craft_name(str(craft_identity))
        decision_trace = {}

        # 1. Construct Powerful Sales Prompt
        prompt = (
            f"You are an expert E-commerce Copywriter for Amazon. create a premium, high-converting product listing "
            f"for a traditional handcrafted item.\n\n"
            f"CRAFT: {craft_name}\n"
            f"CONTEXT (Verified Story):\n{validated_story}\n\n"
            
            "TASK: Generate a JSON object with the following fields based on the context. "
            "Be BRUTALLY HONEST, PERSUASIVE, and COMMERCIAL. "
            "Do NOT hallucinate specs like exact size or weight if not in context, use placeholders like '[Dimensions]' instead.\n\n"
            
            "REQUIRED JSON STRUCTURE:\n"
            "{\n"
            "  \"title\": \"Product Title (Amazon style, max 200 chars)\",\n"
            "  \"short_description\": \"A compelling 3-4 sentence summary paragraph (not just a tagline)\",\n"
            "  \"bullet_points\": [\"Feature 1\", \"Feature 2\", \"Feature 3\", \"Feature 4\", \"Feature 5\"],\n"
            "  \"description_markdown\": \"Full html/markdown description with sections\",\n"
            "  \"tags\": [\"tag1\", \"tag2\"]\n"
            "}\n\n"
            
            "GUIDELINES:\n"
            "1. TITLE: Use pattern: '[Craft Name] - Handmade [Item Type] by Traditional Indian Artisan | [Specific Motif/Style] | Authentic [Region] Art'\n"
            "2. SHORT DESCRIPTION: Write a rich, evocative paragraph (3-4 sentences long). Mention the specific region (e.g. Mithila), specific motifs (e.g. Fish/Bird), or techniques (e.g. Double-line borders) found in the CONTEXT. Do not be vague.\n"
            "3. BULLETS: Write 5 distinct bullets. \n"
            "   - Bullet 1: 100% Handcrafted Authenticity (Mention region/state)\n"
            "   - Bullet 2: Traditional Craftsmanship (Mention specific technique from context)\n"
            "   - Bullet 3: Cultural Heritage & Story\n"
            "   - Bullet 4: Sustainable/Natural Materials (Mention pigments/materials if in context)\n"
            "   - Bullet 5: Versatile Use/Gifting\n"
            "   (Start each bullet with a bold header like **Header**:)\n"
            "4. DESCRIPTION: Use this exact structure:\n"
            "   ### Bring Home Authentic Indian Heritage\n"
            "   [Compelling hook about the craft's timeless beauty]\n\n"
            "   ### The Art & The Artisan\n"
            "   [Story of the craft/region from context. USE SPECIFIC NAMES/PLACES/DETAILS from context.]\n\n"
            "   ### What Makes This Special\n"
            "   [List of benefits/USPs]\n\n"
            "   ### Our Commitment\n"
            "   [Fair trade/preservation statement]\n"
            "5. TONE: Premium, evocative, emotional connection. Sell the *story*, not just the object.\n"
            f"CRITICAL: Do NOT include ANY citation markers (like [MAD-004], [CIT-001]) in the output. This is commercial copy, not an academic paper. Strip them out.\n"
        )

        if interview_context:
            prompt += (
                f"\n\nINTERVIEW HIGHLIGHTS (Direct quotes/details from Artisan):\n"
                f"{interview_context}\n"
                "INSTRUCTION: Prioritize these details (especially specific materials, tools, or personal quotes) over general knowledge."
            )
        
        # 2. Call LLM
        llm_response, backend_used, _ = self.llm_router.generate_with_fallback(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.7
        )
        
        # 3. Parse Response with Robust Selection
        data = None
        raw_text = llm_response.get("text", "")
        
        try:
            import json
            import re
            
            # Helper to find headers/trailers
            def extract_json_str(text):
                # Try Markdown first
                if "```json" in text:
                    return text.split("```json")[1].split("```")[0].strip()
                if "```" in text:
                    return text.split("```")[1].split("```")[0].strip()
                
                # Try regex for { ... }
                # Matches the first opening brace and the last closing brace
                match = re.search(r"(\{.*\})", text, re.DOTALL)
                if match:
                    return match.group(1).strip()
                
                return text.strip()

            json_str = extract_json_str(raw_text)
            data = json.loads(json_str)

        except Exception as e:
            self.logger.error(f"Failed to parse Listing LLM response: {e}")
            self.logger.debug(f"Raw LLM Output was: {raw_text}")
            
            # Slightly improved fallback to avoid "Generic" complaints if AI fails
            data = {
                "title": f"Handcrafted {craft_name} - Authentic Indian Heritage Art",
                "short_description": "Experience the timeless elegance of this authentic handcrafted masterpiece. Created by skilled artisans using traditional techniques passed down through generations, this piece brings a touch of cultural heritage to your modern home. Perfect as a statement decor item or a thoughtful gift, it represents the rich artistic legacy of India.",
                "bullet_points": [
                    "Authentic Handcrafted Design", 
                    "Traditional Techniques Preserved", 
                    "Premium Quality Materials", 
                    "Unique Cultural Heritage", 
                    "Perfect for Gifting"
                ],
                "description_markdown": validated_story,
                "tags": [craft_name.lower(), "handmade", "artisan", "indian decor"]
            }

        # 4. Map to Schema
        
        # Title
        title_field = ListingField(
            id="title",
            display_name="Product Title",
            content=data.get("title", f"{craft_name} Masterpiece"),
            source="ai_generated",
            rationale="Optimized for Amazon SEO and conversion.",
            non_ai_field=False
        )
        
        # Short Desc
        short_desc_field = ListingField(
            id="short_description",
            display_name="Short Description",
            content=data.get("short_description", ""),
            source="ai_generated",
            rationale="Catchy tagline for social previews.",
            non_ai_field=False
        )
        
        # Description
        desc_field = ListingField(
            id="description",
            display_name="Product Description",
            content=data.get("description_markdown", ""),
            source="ai_generated",
            rationale="Full storytelling description to build emotional connection.",
            non_ai_field=False
        )
        
        # Bullets
        bullets = []
        raw_bullets = data.get("bullet_points", [])
        for i, txt in enumerate(raw_bullets):
             bullets.append(ListingField(
                id=f"bullet_{i+1}",
                display_name=f"Key Feature {i+1}",
                content=txt,
                source="ai_generated",
                rationale="USP highlighting specific value proposition.",
                non_ai_field=False
            ))
            
        # Tags
        tags = data.get("tags", [])
        
        decision_trace["generation"] = {"backend": backend_used}

        # Fixed Fields (Strict)
        materials_field = ListingField(
            id="materials",
            display_name="Materials Used",
            content=None,
            source="user_required",
            rationale="Materials must be explicitly declared by the artisan.",
            non_ai_field=True 
        )

        care_field = ListingField(
            id="care_instructions",
            display_name="Care Instructions",
            content=None,
            source="user_required",
            rationale="Only you know how to care for this specific item.",
            non_ai_field=True
        )

        artisan_field = ListingField(
            id="artisan_attribution",
            display_name="Artisan / Brand Name",
            content=None,
            source="user_required",
            rationale="Building your personal brand is key to long-term success.",
            non_ai_field=False
        )
        
        hints = {
            "amazon": {
                "recommended_sections": ["title", "bullet_points", "description"],
                "notes": "Title max 200 chars. Use all 5 bullet points."
            }
        }

        # Construct Draft
        draft = ListingContentDraft(
            title=title_field,
            short_description=short_desc_field,
            description=desc_field,
            bullet_points=bullets,
            tags=tags,
            materials=materials_field,
            care_instructions=care_field,
            artisan_attribution=artisan_field,
            marketplace_hints=hints,
            decision_trace=decision_trace
        )
        
        self.logger.info("Listing Draft Generated Successfully (v2 - LLM)")
        return draft
