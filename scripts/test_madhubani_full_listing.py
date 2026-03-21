from dotenv import load_dotenv
load_dotenv()

import asyncio
import json
import logging
from app.agents.listing_content_assistant import ListingContentAssistant
from app.agents.vector_store import get_vector_store
from app.schemas.marketplace_readiness import MarketplaceReadinessReport

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("test_script")

async def run_test():
    assistant = ListingContentAssistant(logger=logger)
    store = get_vector_store()

    # Inputs from Step 1 & 2
    craft_identity = "Madhubani painting, Mithila region, Bihar, India"
    
    # Visual analysis from json extraction
    visual_analysis = {
      "grounding_data": {
        "subject_matter": {
          "primary_subject": "deity",
          "specific_figures": ["Ganesha"],
          "narrative": "Ganesha holding a lotus and a sweet in his hands"
        },
        "composition": {
          "layout": "central figure",
          "symmetry": "bilateral",
          "use_of_space": "dense",
          "border_style": "double line"
        },
        "motifs": {
          "flora": [],
          "fauna": [],
          "celestial": [],
          "geometric": ["circle", "dot patterns"],
          "human_divine": ["Ganesha"],
          "mythological": []
        },
        "technique": {
          "line_style": "fine/kachni",
          "fill_method": "solid color",
          "line_consistency": "uniform",
          "brushwork": "precise and detailed"
        },
        "color_palette": {
          "dominant_colors": ["red", "yellow", "green", "blue"],
          "background_color": "yellow",
          "outline_color": "black",
          "color_relationships": "bright colors",
          "traditional_colors_present": ["red", "black", "yellow", "green", "blue", "white"]
        },
        "cultural_symbols": {
          "religious": [],
          "auspicious": [],
          "deity_attributes": ["trunk, broken tusk, lotus, sweet"],
          "context": "festival or ritual"
        },
        "confirmed_present": ["Ganesha", "circle", "dot patterns", "red", "yellow", "green", "blue", "black", "white", "trunk", "broken tusk", "lotus", "sweet"]
      }
    }

    interview_data = {
      "subject_matter": {"question": "What is shown in this artwork?", "answer": "This painting depicts Sri Ganesha in Madhubani style. Ganesha is considered the remover of obstacles and symbol of auspicious beginnings. This painting shows Ganesha's divine form and the festive celebration."},
      "technique_time": {"question": "How did you make this and how long did it take?", "answer": "This painting is created in Madhubani art style using fine lines, geometric designs and bright colors. Each section has small decorative patterns. It took approximately 6 to 8 hours to complete especially the fine designs and decorations."},
      "inspiration": {"question": "What inspired you to create this?", "answer": "I was inspired by Indian heritage art styles and depictions of deities. Especially Ganesha's image being a symbol of auspicious beginnings and positivity inspired me to create this artwork."},
      "materials_used": {"question": "What materials did you use?", "answer": "Fine lines and geometric designs with bright colors. Small decorative patterns throughout giving unique beauty to each section of the painting."},
      "unique_quality": {"question": "What makes this piece special?", "answer": "The fine Madhubani decorations, balanced use of colors and decorative borders make it special. The small intricate designs in Ganesha's clothing and ornaments make it even more unique."}
    }
    
    interview_section = ""
    for k, v in interview_data.items():
        interview_section += f"Q: {v['question']}\nA: {v['answer']}\n\n"

    empty_readiness = MarketplaceReadinessReport(
        eligibility_summary={"status": "eligible", "reasoning": []},
        readiness_level="HIGH",
        readiness_description="Test",
        checklist=[], suggested_next_steps=[], positive_signals=[],
        metadata_mapping={}, decision_trace={}, assumptions_and_limits=[],
        agent_version="1.0"
    )

    print("="*60)
    print("STEP 2 - GENERATING BASELINE")
    print("="*60)
    # Baseline uses NO ChromaDB query.
    baseline_result = await assistant.generate_draft(
        craft_identity=craft_identity,
        validated_story="", # NO RAG
        readiness_report=empty_readiness,
        visual_grounding_data=visual_analysis,
        confirmed_facts=visual_analysis["grounding_data"],
        interview_context=interview_section
    )
    baseline_json = baseline_result.model_dump()

    print("="*60)
    print("STEP 3 - GENERATING ENHANCED")
    print("="*60)
    
    # enhanced test runs three queries to chroma to fetch visual chunks
    queries = [
        "Madhubani Ganesha painting techniques motifs",
        "Madhubani color vocabulary cultural symbols",
        "Madhubani listing phrases authenticity"
    ]
    
    retrieved_chunks = []
    for q in queries:
        # allow our visual chunks to be fetched
        results = store.query(query_text=q, k=3, min_similarity=0.40, metadata_filter=None)
        for r in results:
            if r.get("metadata", {}).get("source") == "visual_dataset_analysis":
                if r["text_snippet"] not in retrieved_chunks: # dedup
                    retrieved_chunks.append(r["text_snippet"])
                    
    enhanced_story = "\n".join(retrieved_chunks)
    
    enhanced_result = await assistant.generate_draft(
        craft_identity=craft_identity,
        validated_story=enhanced_story,
        readiness_report=empty_readiness,
        visual_grounding_data=visual_analysis,
        confirmed_facts=visual_analysis["grounding_data"],
        interview_context=interview_section
    )
    enhanced_json = enhanced_result.model_dump()

    print("\n\n" + "="*50)
    print("BASELINE OUTPUT")
    print("="*50)
    print(f"Title: \n{baseline_json.get('title')}\n")
    print(f"Short Description: \n{baseline_json.get('short_description')}\n")
    print(f"Description: \n{baseline_json.get('description', {}).get('content')}\n")
    print(f"Bullet Points: \n" + "\n".join([f"- {b}" for b in baseline_json.get('bullet_points', [])]) + "\n")
    print(f"Tags: \n{', '.join(baseline_json.get('tags', []))}\n")

    print("\n" + "="*50)
    print("ENHANCED OUTPUT")
    print("="*50)
    print(f"Title: \n{enhanced_json.get('title')}\n")
    print(f"Short Description: \n{enhanced_json.get('short_description')}\n")
    print(f"Description: \n{enhanced_json.get('description', {}).get('content')}\n")
    print(f"Bullet Points: \n" + "\n".join([f"- {b}" for b in enhanced_json.get('bullet_points', [])]) + "\n")
    print(f"Tags: \n{', '.join(enhanced_json.get('tags', []))}\n")

if __name__ == "__main__":
    asyncio.run(run_test())
