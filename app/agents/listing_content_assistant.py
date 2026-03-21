import logging
from typing import List, Dict, Any, Optional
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

    async def generate_draft(self, craft_identity: str, validated_story: str, readiness_report: MarketplaceReadinessReport, interview_context: str = None, interview_data: Dict[str, Any] = None, visual_grounding_data: Optional[Dict[str, Any]] = None, confirmed_facts: Optional[Dict[str, Any]] = None) -> ListingContentDraft:
        self.logger.info(f"Generating Listing Draft for {craft_identity}")
        
        craft_name = self._format_craft_name(str(craft_identity))
        decision_trace = {}
        
        # 0. Apply Hallucination Firewall to story
        # This prevents generic RAG knowledge from leaking into listing if not in image
        filtered_story = self._filter_story_against_facts(
            validated_story, confirmed_facts
        )
        
        self.logger.info(
            f"[Hallucination Firewall] Story length "
            f"before: {len(validated_story)}, after: {len(filtered_story)}"
        )

        # Build grounding constraint
        grounding_constraint = (
            self._build_grounding_constraint(
                confirmed_facts
            )
        )

        import re

        # Sanitize known STT translation errors
        # before injecting into prompt
        if interview_context:
            interview_context = re.sub(
                r'dancing pose',
                'Govardhan mudra',
                interview_context,
                flags=re.IGNORECASE
            )
            interview_context = re.sub(
                r'nritya bhangi',
                'Govardhan mudra',
                interview_context,
                flags=re.IGNORECASE
            )
            interview_context = re.sub(
                r'nritya mudra',
                'Govardhan mudra',
                interview_context,
                flags=re.IGNORECASE
            )

        if interview_data:
            # Also sanitize in interview_data
            # answers if present
            answers = interview_data.get(
                'answers', []
            )
            for answer in answers:
                if 'english_translation' in answer:
                    answer['english_translation'] = re.sub(
                        r'dancing pose',
                        'Govardhan mudra',
                        answer['english_translation'],
                        flags=re.IGNORECASE
                    )

        # Build interview section
        interview_section = ""
        if interview_context:
            interview_section = (
                f"\nTIER 1 — ARTISAN TESTIMONY "
                f"(ABSOLUTE HIGHEST AUTHORITY):\n"
                f"The following comes directly "
                f"from the artist who created "
                f"this work. Every statement "
                f"is primary source fact.\n\n"
                f"{interview_context}\n\n"
                f"ARTISAN AUTHORITY RULES:\n"
                f"1. If artisan names a deity or "
                f"sacred figure — that name IS "
                f"the title subject. Use it exactly."
                f" Do not substitute with 'a figure'"
                f" or 'dancing figure'.\n"
                f"2. If artisan describes the pose "
                f"or subject — use their description"
                f" in paragraphs 1 and 2. It "
                f"supersedes any AI visual label.\n"
                f"3. If artisan names technique, "
                f"material, or time — use those "
                f"exact details in paragraph 2.\n"
                f"4. If artisan expresses inspiration"
                f" or family tradition — include "
                f"this in paragraph 2.\n"
                f"5. The artisan is the ONLY "
                f"authority on what their artwork "
                f"depicts and what it means.\n"
            )

        # Build prompt
        prompt = f"""You are generating a \
respectful, accurate product listing \
for a sacred Indian devotional artwork.

This listing will be read by buyers \
who deeply respect Indian culture and \
tradition. Accuracy and cultural \
sensitivity are essential.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SOURCE HIERARCHY — FOLLOW EXACTLY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TIER 1 — ARTISAN TESTIMONY
Highest authority. Use for: subject \
identity, deity name, technique, time, \
inspiration, meaning, materials.
Overrides all other sources.

TIER 2 — AI VISUAL DETECTION
Spatial facts only. Use for: what is \
physically present, colors, composition.
Never use AI object labels literally —
they are shape detection not cultural
identification.

TIER 3 — CULTURAL HERITAGE CONTEXT
Historical background and cultural depth.
Use for paragraph 3 only.
Never overrides Tier 1 or Tier 2.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{interview_section or "TIER 1: No interview data available."}

{grounding_constraint or "TIER 2: No visual grounding available."}

TIER 3 — CULTURAL HERITAGE CONTEXT:
Art Form: {craft_name}
{filtered_story or 
 self._get_fallback_heritage(craft_name)}

{self._build_cultural_vocabulary_section(craft_name)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
GENERATE THIS EXACT JSON:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{{
  "title": "...",
  "short_description": "...",
  "bullet_points": ["...", "...", "...", "...", "..."],
  "description_markdown": "...",
  "tags": ["...", "...", "..."]
}}

TITLE RULES:
- Format exactly:
  [Art Form] | [Subject from Tier 1] |
  Handmade [Item Type] | [Region] Art |
  Wall Decor Gift
- Subject MUST come from artisan \
  testimony if available.
- If artisan named Lord Krishna,
  Shrinathji, or any deity — use \
  that exact name. Never substitute
  with "Figure" or "Dancing Figure".
- Maximum 200 characters. No hashtags.

SHORT DESCRIPTION (exactly 3 sentences):
- Sentence 1: Subject and visual presence.
  Use artisan subject name plus confirmed
  visual elements with correct cultural
  vocabulary from RAG context.
- Sentence 2: Technique and craft.
  Use artisan exact technique description
  and time investment from Tier 1.
- Sentence 3: Cultural significance.
  Use heritage context from Tier 3.

CRITICAL FORMATTING RULE:
Do NOT include any paragraph labels,
headers, or section titles in the
output. Do not write 'Paragraph 1',
'VISUAL PRESENCE', 'ARTISAN AND CRAFT'
or any similar label.
Write ONLY the paragraph text itself.
The full description must be five
clean paragraphs of flowing prose
with no labels, no headers, no
section titles, no numbering.

FULL DESCRIPTION (exactly 5 paragraphs,
each separated by a blank line):

Paragraph 1 — VISUAL PRESENCE:
Source: Tier 1 subject identification \
plus Tier 2 spatial facts.
Use artisan name for the central subject.
Describe every visible element using
culturally correct vocabulary from
RAG context — not AI shape labels.
Describe colors, composition, objects
with their correct cultural names.

Paragraph 2 — ARTISAN AND CRAFT:
Source: Tier 1 ONLY.
Use artisan exact words where possible.
Include: technique, time investment,
personal inspiration, family tradition,
what makes this specific piece unique.
This paragraph must sound like it comes
from the human creator.

Paragraph 3 — ORIGIN AND HERITAGE:
Source: Tier 3 ONLY.
Historical origin, regional significance,
cultural and devotional tradition.
No visual claims in this paragraph.

Paragraph 4 — MATERIALS AND MAKING:
Source: Tier 1 primary, Tier 3 supporting.
Artisan stated materials first.
Traditional materials as context.

Paragraph 5 — MEANING AND RESONANCE:
Source: Tier 1 plus Tier 3.
Artisan stated inspiration and meaning.
Cultural and devotional significance.
Why this specific painting matters.

BULLET POINTS (exactly 5):
Each references specific Tier 1 detail
or Tier 2 confirmed element with correct
cultural name from RAG.
No generic statements.
No bold headers.
Must be true of THIS painting only.

TAGS (10-15 tags):
Include artisan named deity or subject.
Include artform and regional terms.
Include culturally accurate terms
from RAG context.
Include buyer intent terms.
No hashtag symbols. Lowercase.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CULTURAL SENSITIVITY RULES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. This artwork may depict a sacred deity
   revered by hundreds of millions.
   Treat with the respect a museum
   curator would use.
2. Use the deity correct name and correct
   iconographic description.
3. Do NOT reduce a sacred deity to
   "a figure" or "a dancing figure".
4. The Govardhan mudra raised arm is NOT
   dancing. It depicts Lord Krishna
   lifting the Govardhan mountain.
   Describe it as Govardhan mudra.
5. Use correct vocabulary:
   mor pankh not fan,
   shankh or bansuri not trumpet,
   haveli model not small house,
   pitambar not skirt,
   kanthimala not necklace,
   mukut not crown,
   prabhamandala not halo.
6. Write as someone who deeply respects
   Indian devotional art.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CRITICAL: Return ONLY valid JSON.
No markdown. No explanation.
No text before or after the JSON.
"""
        
        # 2. Call LLM
        llm_response, backend_used, _ = await self.llm_router.generate_with_fallback(
            prompt=prompt,
            max_tokens=1500,
            temperature=0.3
        )
        
        # 3. Parse Response with Robust Selection
        data = None
        raw_text = llm_response.get("text", "")
        import os as _os
        _dump_path = _os.path.join(
            _os.getenv("CRAFTCONNECT_DATA_DIR", "data"),
            "temp", "llm_raw_dump.txt"
        )
        _os.makedirs(_os.path.dirname(_dump_path), exist_ok=True)
        with open(_dump_path, "w", encoding="utf-8") as f:
            f.write(raw_text)
        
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
            data = json.loads(json_str, strict=False)

        except Exception as e:
            self.logger.error(f"Failed to parse Listing LLM response: {e}")
            self.logger.debug(f"Raw LLM Output was: {raw_text}")
            
            # Slightly improved fallback to avoid "Generic" complaints if AI fails
            data = {
                "title": (
                    f"{craft_name} | Handmade Traditional "
                    f"Wall Art | Authentic Indian Heritage"
                ),
                "short_description": (
                    f"This handcrafted {craft_name} piece "
                    f"is created using traditional techniques "
                    f"passed down through generations of "
                    f"skilled artisans. The artwork reflects "
                    f"the rich cultural heritage of its "
                    f"region of origin. A meaningful addition "
                    f"to any home or a thoughtful gift for "
                    f"those who appreciate authentic "
                    f"Indian art."
                ),
                "bullet_points": [
                    (f"Authentic {craft_name}: Handcrafted "
                     f"using traditional techniques by "
                     f"skilled regional artisans"),
                    ("Natural Materials: Created with "
                     "traditional natural pigments and "
                     "materials specific to this artform"),
                    ("Cultural Heritage: Represents "
                     "living craft tradition of its region "
                     "of origin"),
                    ("Unique Piece: Each artwork is "
                     "individually handcrafted — no two "
                     "pieces are identical"),
                    ("Versatile Display: Suitable as wall "
                     "art, sacred space decor, or "
                     "meaningful gift")
                ],
                "description_markdown": validated_story,
                "tags": [
                    craft_name.lower(),
                    "handmade",
                    "traditional indian art",
                    "wall art",
                    "home decor",
                    "artisan craft",
                    "indian heritage",
                    "authentic",
                    "handcrafted gift"
                ]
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
            content=data.get("description_markdown", "") or data.get("description", ""),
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

    def _build_grounding_constraint(
        self,
        confirmed_facts: dict | None
    ) -> str:
        """
        Builds constraint section for prompts.
        Both preventive (what NOT to do) and
        generative (what TO do with facts).
        Returns empty string if no confirmed facts.
        """
        if not confirmed_facts:
            return ""

        confirmed_present = confirmed_facts.get(
            "confirmed_present", []
        )

        # Sanitize AI shape labels that are
        # culturally inaccurate for Indian
        # devotional art
        SHAPE_LABEL_CORRECTIONS = {
            "dancing figure": "central divine figure",
            "dancing pose": "sacred mudra pose",
            "a dancing figure": "central divine figure",
            "figure in a dancing pose": 
                "central divine figure in sacred mudra",
            "fan": "sacred hand-held object",
            "trumpet": "sacred instrument",
            "small house": "sacred structure",
            "skirt": "sacred lower garment",
        }

        confirmed_present = [
            SHAPE_LABEL_CORRECTIONS.get(
                item.lower(), item
            )
            for item in confirmed_present
        ]

        visible_chars = confirmed_facts.get(
            "visible_characters", []
        )

        visible_chars = [
            SHAPE_LABEL_CORRECTIONS.get(
                item.lower(), item
            )
            for item in visible_chars
        ]
        colors = confirmed_facts.get(
            "confirmed_colors", []
        )
        style = confirmed_facts.get(
            "confirmed_style", ""
        )
        composition = confirmed_facts.get(
            "composition", ""
        )
        background = confirmed_facts.get(
            "background", ""
        )
        confidence_notes = confirmed_facts.get(
            "confidence_notes", ""
        )

        if not any([
            confirmed_present,
            visible_chars,
            colors,
            style
        ]):
            return ""

        constraint_lines = [
            "\nCONFIRMED VISUAL FACTS "
            "(from direct Nova Lite image analysis):"
        ]

        if confirmed_present:
            constraint_lines.append(
                f"TIER 2 — AI SHAPE DETECTION "
                f"(spatial facts only):\n"
                f"The following elements were "
                f"detected by AI vision analysis. "
                f"These are shape and position "
                f"observations ONLY — they are "
                f"NOT culturally accurate names.\n"
                f"AI-detected shapes: "
                f"{', '.join(confirmed_present)}\n"
                f"CRITICAL: Do NOT use these AI "
                f"labels literally in the listing. "
                f"Examples of AI label errors:\n"
                f"- 'a fan' may be a mor pankh "
                f"(peacock feather fan)\n"
                f"- 'a trumpet' may be a shankh "
                f"(conch shell) or bansuri (flute)\n"
                f"- 'a small house' may be a "
                f"Nathdwara haveli model (sacred "
                f"temple miniature)\n"
                f"- 'a skirt' may be a pitambar "
                f"(sacred Vaishnava dhoti)\n"
                f"- 'a necklace' may be kanthimala "
                f"(sacred Vaishnava initiated beads)\n"
                f"Use artisan testimony and RAG "
                f"cultural context to identify "
                f"objects correctly. Use the "
                f"culturally accurate name, "
                f"not the AI shape label.\n"
            )

        if visible_chars:
            constraint_lines.append(
                f"Visible figures — describe physical "
                f"appearance, pose, garments, and "
                f"ornamentation in detail — do NOT "
                f"name or identify as specific "
                f"religious figures unless artisan "
                f"interview explicitly states "
                f"name: {', '.join(visible_chars)}"
            )

        if colors:
            constraint_lines.append(
                f"Confirmed color palette (use these "
                f"specific colors in descriptions): "
                f"{', '.join(colors)}"
            )

        if style:
            constraint_lines.append(
                f"Confirmed visual style: {style}"
            )

        if composition:
            constraint_lines.append(
                f"Composition: {composition}"
            )

        if background:
            constraint_lines.append(
                f"Background: {background}"
            )

        if confidence_notes:
            constraint_lines.append(
                f"Uncertain areas — do NOT assert "
                f"as confirmed facts: "
                f"{confidence_notes}"
            )

        constraint_lines.extend([
            "\nHARD CONSTRAINTS (what NOT to do):",
            "1. Do NOT describe visual elements "
            "not in confirmed_present above.",
            "2. Do NOT name specific deities or "
            "religious figures unless artisan "
            "interview data explicitly names them.",
            "3. Do NOT treat RAG cultural context "
            "as visual description — RAG tells you "
            "about artform tradition NOT about "
            "what is in this specific painting.",
            "4. Colors must match confirmed palette "
            "above — do not invent colors.",
            "5. Do NOT add figures, animals, objects "
            "not in confirmed_present.",
            "6. Do NOT mention Radha, gopis, cows, "
            "Yamuna river unless they appear in "
            "confirmed_present or artisan "
            "explicitly named them.\n",

            "\nDESCRIPTIVE REQUIREMENTS "
            "(what TO do with confirmed facts):",
            "1. The full_description paragraph 1 "
            "must describe confirmed visual elements "
            "with specificity — figure pose, "
            "garments, ornamentation, placement, "
            "colors. Use visible_characters details.",
            "2. Every confirmed_present element "
            "must appear somewhere in the listing.",
            "3. Describe spatial relationships "
            "using composition notes.",
            "4. Use sensory language — pearl "
            "necklaces feel luminous, petals feel "
            "layered and dense, gold embellishments "
            "feel jewel-like.",
            "5. RAG cultural context belongs in "
            "paragraph 3 and 5 of full_description "
            "only. Paragraphs 1 and 2 must be "
            "grounded in confirmed visual facts "
            "and artisan interview exclusively.\n"
        ])

        return "\n".join(constraint_lines)

    def _get_visual_vocabulary(
        self,
        artform: str
    ) -> str:
        """
        Retrieves visual vocabulary from dataset
        analysis chunks stored in ChromaDB.
        Returns raw text of matching chunks.
        """
        try:
            from app.agents.vector_store import get_vector_store
            store = get_vector_store()
            if not store:
                return ""

            results = store.query(
                query_text=(
                    f"{artform} painting techniques "
                    f"motifs vocabulary listing"
                ),
                k=3,
                min_similarity=0.40,
                metadata_filter={
                    "source": "visual_dataset_analysis"
                }
            )

            if results:
                docs = [r["text_snippet"] for r in results]
                return "\n\n".join(docs)
            return ""

        except Exception as e:
            self.logger.warning(
                f"Visual vocabulary retrieval failed: {e}"
            )
            return ""

    def _build_cultural_vocabulary_section(
        self,
        craft_name: str
    ) -> str:
        """
        Builds the TIER 3 CULTURAL VOCABULARY
        prompt section from ChromaDB dataset
        analysis chunks.
        """
        visual_vocab = self._get_visual_vocabulary(
            artform=craft_name
        )

        if not visual_vocab:
            return ""

        return (
            f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"TIER 3 — CULTURAL VOCABULARY\n"
            f"(Extracted from {craft_name} dataset "
            f"analysis — USE THESE TERMS ACTIVELY)\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"{visual_vocab}\n\n"
            f"INSTRUCTION: The terms above are "
            f"culturally accurate vocabulary for "
            f"this artform extracted from analysis "
            f"of 90+ authentic pieces.\n"
            f"You MUST weave these specific terms "
            f"naturally into the listing.\n\n"
            f"Specifically USE:\n"
            f"- Technique names (Kachni, Bharni)\n"
            f"- Motif names (Ashtadal, Matsya, "
            f"Aripana, Kohbar)\n"
            f"- Regional terminology (Mithila)\n"
            f"- Quality descriptors from the "
            f"vocabulary above\n\n"
            f"Do NOT use these terms if they "
            f"contradict what is visually confirmed "
            f"in the image.\n"
            f"Do USE them if they are consistent "
            f"with the visual analysis.\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        )

    def _filter_story_against_facts(self, story_text: str, confirmed_facts: dict | None) -> str:
        """Removes sentences containing visual elements not in confirmed_present."""
        if not confirmed_facts:
            return story_text
        
        confirmed_present = [e.lower() for e in confirmed_facts.get("confirmed_present", [])]
        if not confirmed_present:
            return story_text
        
        high_risk_entities = [
            "radha", "gopis", "gopi",
            "cow", "cows", "yamuna",
            "gopika", "gopikas",
            "river bank", "riverbank"
        ]
        
        import re
        sentences = re.split(r'(?<=[.!?])\s+', story_text)
        filtered = []
        removed = 0
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            risky_entities_found = [risk for risk in high_risk_entities if risk in sentence_lower]
            
            if risky_entities_found:
                # Never filter heritage and
                # cultural origin sentences
                heritage_keywords = [
                    "vallabhacharya",
                    "pushti marg",
                    "nathdwara",
                    "1671",
                    "svarup seva",
                    "temple backdrop",
                    "16th century",
                    "devotional sect",
                    "pichwai originated",
                ]
                is_heritage = any(
                    kw in sentence_lower
                    for kw in heritage_keywords
                )
                
                if is_heritage:
                    filtered.append(sentence)
                    continue
                
                any_confirmed = any(
                    any(risk in cp 
                        for cp in confirmed_present)
                    for risk in risky_entities_found
                )
                
                if not any_confirmed:
                    removed += 1
                    self.logger.warning(
                        f"[Hallucination Firewall] "
                        f"Removed sentence with "
                        f"unconfirmed entities "
                        f"{risky_entities_found}: "
                        f"{sentence[:80]}..."
                    )
                    continue

            filtered.append(sentence)
        
        if removed:
            self.logger.info(
                f"[Hallucination Firewall] Removed {removed} sentences containing generic/unconfirmed elements."
            )
        
        return " ".join(filtered)

    def _get_fallback_heritage(
        self, craft_name: str
    ) -> str:
        fallbacks = {

            "PICHWAI": """
Pichwai is a sacred devotional art
form that originated in Nathdwara,
Rajasthan. The town of Nathdwara was
established in 1671-72 when the
Shrinathji idol — a form of Lord
Krishna — was relocated from Mathura
to protect it from Mughal persecution.
The word Pichwai comes from the
Sanskrit pichha (back) and vstra
(cloth), meaning that which hangs
at the back. These large cloth
paintings serve as sacred backdrop
hangings behind the Shrinathji idol
during svarup seva — the daily ritual
of dressing and presenting the deity.

Pichwai is directly associated with
the Pushti Marg devotional sect
founded by the philosopher-saint
Vallabhacharya in the 16th century.
Pushti Marg, meaning the path of
grace, emphasizes direct loving
devotion to Lord Krishna as
Shrinathji. Each Pichwai painting
corresponds to a specific festival,
season, or time of day in the
Pushti Marg liturgical calendar.
The Kamal Pichwai (lotus) is
associated with the monsoon festival
of Hindola. The Govardhan Pichwai
depicts the mountain-lifting episode.
The Sharad Pichwai depicts the
autumn moonlit night.

The tradition is maintained by
families of hereditary painters
called chitrakars in Nathdwara.
Painting is considered a form of
seva — sacred service to the deity.
Natural mineral pigments, gold leaf,
and hand-prepared colors on cloth
or paper are traditional materials.
The Nathdwara school is distinguished
by its flat perspective, jewel-like
colors, and strict iconographic rules.
Other regional schools include
Udaipur, Jaipur, and Deccan styles
each with distinct border treatments.
Pichwai is now a GI-protected artform
of Rajasthan, recognized as a living
350-year tradition of sacred art.
""",

            "MADHUBANI": """
Madhubani painting — also known as
Mithila painting — is one of India's
oldest living art traditions, with
roots traced back over 2500 years
to the time of the Ramayana. It
originates from the Mithila region
of Bihar, the cultural heartland
of the ancient kingdom of Videha.
Legend holds that King Janak of
Mithila commissioned paintings for
the wedding of his daughter Sita
to Lord Ram, establishing the
tradition that has continued
through generations of women.

Traditionally painted by women on
the freshly plastered mud walls of
homes during festivals, weddings,
and rites of passage, Madhubani
art was a woman's sacred practice
transmitted from mother to daughter.
The subjects are drawn from Hindu
mythology — Krishna Lila, Rama
Sita, Durga, Kali, Surya, and
scenes from the Mahabharata and
Ramayana. The style is characterized
by bold geometric borders, intricate
linear patterns, no empty spaces,
and the use of natural colors made
from turmeric, indigo, sandalwood,
and crushed minerals.

There are five distinct styles within
Madhubani: Bharni (filled with color),
Kachni (fine line work), Tantrik
(esoteric symbols), Godna (tattoo
patterns), and Kohbar (wedding art).
The Maithil Brahmin women and Dusadh
community women each have distinct
stylistic traditions. Madhubani was
first documented internationally
after the Bihar earthquake of 1934
when British officer William Archer
photographed the wall paintings.
It received GI status in 2007 and
is now one of India's most
internationally recognized folk art
traditions.
""",

            "WARLI": """
Warli painting is one of India's
oldest tribal art traditions, created
by the Warli tribe — the largest
tribal group in Maharashtra — from
the Palghar, Nashik, and Thane
districts of the Western Ghats.
The Warli people have been practicing
this art form for over 2500 years,
making it one of the oldest surviving
art traditions in the world. The
name Warli comes from the word
warla meaning a piece of land or
field, reflecting the deep connection
of this art to agricultural life.

Traditional Warli paintings are
painted in white rice paste on a
red-ochre background of mud and
cow dung on walls of homes. The
art is exclusively painted for
ritual occasions — weddings, harvests,
and important life events. The central
motif is the Tarpa dance — a circular
dance performed around the Tarpa
(a wind instrument) — symbolizing
the cycle of life, death, and rebirth.
All human and animal figures are
constructed from two triangles joined
at their tips, representing the
cosmic male and female principles.
Circles represent the sun and moon.
Squares represent the sacred enclosure
of the village.

The Warli painting tradition was
documented in the 1970s by Jivya
Soma Mashe, who is considered the
father of modern Warli art. The
tradition was adapted from walls
to paper and canvas through the
work of the Adivasi art collective
in the 1970s. Today Warli art is
recognized as a major tribal art
tradition and is protected by the
Indian government. The geometric
simplicity of Warli figures has
inspired artists and designers
worldwide while the tradition
remains a living sacred practice
in Warli villages.
""",

            "GOND": """
Gond art is the visual tradition of
the Gond people — the largest tribal
community in India — from the dense
forests of Madhya Pradesh, Chhattisgarh,
Andhra Pradesh, and Maharashtra.
The word Gond comes from the Dravidian
word kond meaning green mountains.
The Gond people have inhabited central
India for thousands of years and their
art tradition is one of the oldest
and richest tribal traditions in the
subcontinent. The Gondi worldview
holds that all living things — trees,
birds, animals, rivers — contain
a spirit, and Gond art is the
expression of that spiritual vision.

The defining visual language of Gond
art is the digna — intricate patterns
of dots, dashes, lines, and geometric
shapes that fill every form. These
patterns are called bhirri in the
Gondi language. Traditional Gond
art was painted on the walls of
homes using natural colors from
charcoal (black), colored soil
(red and yellow), cow dung (grey),
plant sap, and crushed leaves. No
area is left empty — every form is
densely filled with pattern, creating
a visual energy called Gond vitality.
Subjects include the Gond creation
myth, the Mahua tree (sacred to Gond
people), the Bison, the Peacock,
and deities of the Gond pantheon.

The modern Gond painting movement
was pioneered by Jangarh Singh Shyam
from Patangarh village in Madhya
Pradesh, who was discovered by the
artist Jagdish Swaminathan in 1981
at the Bharat Bhavan cultural center
in Bhopal. Jangarh adapted Gond wall
art to paper and canvas, creating
a new visual language that brought
international recognition to this
tribal tradition. Today artists like
Venkat Raman Singh Shyam, Nankusia
Shyam, and Bhajju Shyam carry the
tradition forward. Gond art is now
exhibited in major museums worldwide
and is recognized as a major
contemporary tribal art movement.
""",

            "KALIGHAT": """
Kalighat painting is a unique urban
folk art tradition that emerged in
19th century Kolkata near the famous
Kalighat Kali temple — one of the
51 Shakti Peethas of India. The
art form was created by the patua
community — traditional scroll
painters from Bengal — who migrated
to Kolkata to sell devotional images
to pilgrims visiting the Kalighat
temple. Beginning around 1800, these
painters adapted their traditional
jadupatua scroll painting style to
produce single-sheet paintings for
the urban market, creating an entirely
new art form in the process.

The distinctive style of Kalighat
painting is immediately recognizable:
bold sweeping brushstrokes, simplified
rounded forms, flat washes of bright
color, and strong black outlines.
The painters used imported mill-made
paper and commercial watercolors,
embracing new materials as tools
of creative expression. Early
subjects were religious — goddess
Kali, Durga, Lakshmi, Saraswati,
and scenes from Hindu epics. As
the 19th century progressed, Kalighat
artists began documenting social
life with biting satirical wit —
corrupt priests, westernized Bengali
babus, unfaithful wives, and the
social contradictions of colonial
Calcutta. This social commentary
makes Kalighat one of the earliest
forms of political cartooning in
India.

The Kalighat tradition declined in
the early 20th century with the
advent of lithography and cheap
printed images. It was rediscovered
by art historians in the 1960s and
is now recognized as a major
contribution to Indian art history.
The Victoria and Albert Museum in
London holds the largest collection
of Kalighat paintings in the world.
The tradition is kept alive today
by a small number of patua families
in Kolkata and in the Medinipur
district of West Bengal.
""",

            "KANGRA": """
Kangra painting is the most celebrated
school of Pahari miniature painting,
named after the Kangra kingdom in
the foothills of the Himalayas in
present-day Himachal Pradesh. The
tradition emerged in the mid-18th
century as a distinct style, reaching
its golden age under the patronage
of Raja Sansar Chand of Kangra
(reigned 1775-1823), who was himself
a passionate connoisseur of art.
Under his patronage, Kangra painting
reached heights of lyrical beauty
that have rarely been surpassed
in Indian art history.

The defining subject of Kangra
painting is the Radha-Krishna love
story — specifically the Gita Govinda
of Jayadeva and the Bihari Satsai
of Bihari Lal. The paintings depict
the divine love of Radha and Krishna
in lush natural settings of the
Braj region — lotus ponds, forest
groves, moonlit nights, and the
banks of the Yamuna. The Kangra
style is characterized by delicate
fine brushwork, luminous jewel-like
colors (particularly a distinctive
turquoise blue and warm yellow),
soft rounded feminine figures,
and lyrical attention to nature —
flowering trees, birds, clouds,
and rain are painted with exquisite
sensitivity. The faces of Kangra
figures are recognizable by their
distinctive profile with elongated
eyes, arched brows, and a delicate
pointed chin.

The artists of Kangra were drawn
from the Guler school of painting,
itself a branch of the earlier
Mughal atelier tradition. The master
painters of the Guler-Kangra school
include Manaku and Nainsukh, who
are considered among the greatest
painters in Indian art history.
After the death of Sansar Chand
and the Gurkha invasion, the Kangra
tradition dispersed to other Pahari
courts. Today Kangra painting is
preserved and practiced in Himachal
Pradesh, recognized as a major
classical tradition of Indian art.
""",

            "KERALA_MURAL": """
Kerala Mural painting is one of
India's most sophisticated classical
art traditions, with a history
spanning over a thousand years.
The tradition is found on the walls
and ceilings of temples, palaces,
and cave shrines across Kerala,
with the earliest surviving examples
dating to the 9th century. The
word mural comes from the Latin
murus meaning wall — these paintings
are literally inseparable from the
sacred architecture they inhabit.
The most celebrated examples are
found at the Mattancherry Palace
in Kochi, the Krishnapuram Palace
in Alappuzha, and the Shiva temple
at Ettumanoor.

The technique of Kerala Mural
painting follows the ancient text
Chitrasutra from the Vishnudharmottara
Purana — a Sanskrit treatise on
painting composed before the 7th
century. The paintings use exclusively
five natural colors called panchavarna:
white from lime, yellow from turmeric
or yellow arsenic, red from cinnabar
or red ochre, green from a mixture
of yellow and indigo, and black from
charcoal or lamp soot. These five
colors are combined to create the
entire visual world of Kerala Mural.
No blue is used — the distinctive
green of Kerala Mural comes from
mixing yellow and black. The faces
follow strict iconographic rules
derived from the Hastalakshana
Deepika — a treatise on hand gestures
and facial expressions in classical
Kerala art.

The subjects of Kerala Mural are
drawn from the Ramayana, Mahabharata,
Bhagavata Purana, and the stories
of Shiva and the Goddess. The style
is characterized by bold confident
outlines, flat areas of pure color,
elaborate crown and jewelry designs,
and the distinctive facial type of
Kerala classical art — large almond
eyes, arched brows, a straight nose,
and a composed serene expression.
The tradition was nearly lost in
the 20th century but was revived
through the efforts of artists and
scholars at the Kerala Lalithakala
Akademi. Today it is taught in
fine arts colleges across Kerala
and practiced by a new generation
of mural artists.
""",
        }
        return fallbacks.get(
            craft_name.upper(), ""
        )
