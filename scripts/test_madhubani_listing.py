import asyncio
import json
import logging
from app.agents.listing_content_assistant import ListingContentAssistant
from app.agents.vector_store import get_vector_store
from app.schemas.marketplace_readiness import MarketplaceReadinessReport

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_script")

async def run_test():
    assistant = ListingContentAssistant(logger=logger)
    
    from app.agents.rag_retrieval_engine import RAGRetrievalEngine
    store = get_vector_store()
    rag_engine = RAGRetrievalEngine(vector_store=store)
    
    # Store the original query method to mock the metadata filter
    original_query = store.query
    
    def mocked_baseline_query(query_text, k=5, min_similarity=0.45, metadata_filter=None):
        forced_filter = {"source": {"$ne": "visual_dataset_analysis"}}
        return original_query(query_text, k=k, min_similarity=min_similarity, metadata_filter=forced_filter)

    # Test inputs
    craft_id = "Madhubani painting"
    classifier_output = {"predicted_class": "MADHUBANI"}
    visual_data = {
        "grounding_data": {
            "main_subjects": ["Krishna", "Radha"],
            "objects": ["peacocks", "lotus flowers"],
            "color_palette": ["red", "black"],
            "artform_visual_style_observed": "Madhubani"
        }
    }
    
    empty_readiness = MarketplaceReadinessReport(
        eligibility_summary={"status": "eligible", "reasoning": []},
        readiness_level="HIGH",
        readiness_description="Test",
        checklist=[], suggested_next_steps=[], positive_signals=[],
        metadata_mapping={}, decision_trace={}, assumptions_and_limits=[],
        agent_version="1.0"
    )

    print("Running BASELINE generation (WITHOUT visual knowledge)...")
    store.query = mocked_baseline_query
    
    try:
        base_retrieval = rag_engine.retrieve(classifier_output, "img_1", "miss_1", k=5)
        base_story = " ".join([r.text_snippet for r in base_retrieval.retrievals])
        
        baseline_result = await assistant.generate_draft(
            craft_identity=craft_id,
            validated_story=base_story,
            readiness_report=empty_readiness,
            visual_grounding_data=visual_data
        )
        baseline_json = baseline_result.model_dump()
    finally:
        store.query = original_query

    print("\nRunning ENHANCED generation (WITH visual knowledge)...")
    
    retrieved_chunks_log = []
    def spied_query(query_text, k=5, min_similarity=0.45, metadata_filter=None):
        results = original_query(query_text, k=k, min_similarity=min_similarity, metadata_filter=metadata_filter)
        for r in results:
            if r.get("metadata", {}).get("source") == "visual_dataset_analysis":
                retrieved_chunks_log.append({
                    "query": query_text,
                    "section": r.get('metadata', {}).get('section', 'Unknown'),
                    "score": r.get('similarity', 0)
                })
        return results
        
    store.query = spied_query
    
    try:
        enh_retrieval = rag_engine.retrieve(classifier_output, "img_1", "miss_1", k=5)
        enh_story = " ".join([r.text_snippet for r in enh_retrieval.retrievals])
        
        enhanced_result = await assistant.generate_draft(
            craft_identity=craft_id,
            validated_story=enh_story,
            readiness_report=empty_readiness,
            visual_grounding_data=visual_data
        )
        enhanced_json = enhanced_result.model_dump()
    finally:
        store.query = original_query

    # Display results
    print("\n" + "="*50)
    print("COMPARISON RESULTS")
    print("="*50)
    
    print(f"\nBASELINE title:\n{baseline_json.get('title')}")
    print(f"\nENHANCED title:\n{enhanced_json.get('title')}")
    
    print(f"\n{'-'*30}")
    print(f"BASELINE short description:\n{baseline_json.get('short_description')}")
    print(f"\nENHANCED short description:\n{enhanced_json.get('short_description')}")
    
    print(f"\n{'-'*30}")
    
    # Find cultural terms (rough check for specific expected vocabulary)
    cultural_terms = ["kachni", "bharni", "aripana", "matsya", "kohbar", "mithila", "ashtadal", "fear of empty space"]
    
    def extract_terms(text):
        found = []
        if not text: return found
        text_lower = str(text).lower()
        for term in cultural_terms:
            if term in text_lower:
                found.append(term)
        return found
        
    base_text = json.dumps(baseline_json)
    enh_text = json.dumps(enhanced_json)
    
    base_terms = extract_terms(base_text)
    enh_terms = extract_terms(enh_text)
    
    print(f"BASELINE uses these cultural terms:\n{base_terms if base_terms else 'None found from mapping'}")
    print(f"ENHANCED uses these cultural terms:\n{enh_terms if enh_terms else 'None found from mapping'}")

    print(f"\n{'-'*30}")
    print("RETRIEVAL REPORT")
    print(f"\nDid visual chunks get retrieved? {'YES' if retrieved_chunks_log else 'NO'}")
    for log in retrieved_chunks_log:
        print(f"- Fetched {log['section']} with score {log['score']:.2f} (Query: '{log['query']}')")

if __name__ == "__main__":
    asyncio.run(run_test())
