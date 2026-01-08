
import logging
import sys
import shutil
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

# Setup simple logging
logging.basicConfig(level=logging.INFO)

from app.agents.rag_retriever_agent import RAGRetrieverAgent
from app.knowledge.loader import KnowledgeLoader

from app.knowledge.loader import KnowledgeLoader

# Log to absolute file path to avoid encoding issues
with open("debug_log.txt", "w", encoding="utf-8") as f:
    f.write("Starting test run\n")

def log(msg):
    print(msg)
    with open("debug_log.txt", "a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")

def test_phase9_rag():
    log("Testing Phase 9 RAG Pipeline")
    log("==============================\n")
    
    log("Cleaned up old ChromaDB (or failed to)")
            
    # 1. Initialize Agent (Should trigger Knowledge Loader)
    log("1. Initializing RAG Agent...")
    agent = RAGRetrieverAgent()
    
    # Verify vector store has items
    count = agent.vector_store.collection.count()
    log(f"   Documents in Vector DB: {count}")
    
    if count > 0:
        peek = agent.vector_store.collection.peek(limit=1)
        log(f"   DB Sample Metadata: {peek['metadatas'][0]}")
    
    # Debug Query
    q_text = "Madhubani painting tradition origin technique materials"
    log(f"\n   [DEBUG] Running raw query with text: '{q_text}'")
    raw = agent.vector_store.query(q_text, k=5, min_similarity=0.0)
    log(f"   Raw results: {len(raw)}")
    if raw:
        for i, r in enumerate(raw):
            log(f"   Result {i}: Score={r['similarity']}, Text={r['text_snippet'][:50]}...")

    log("\n   [DEBUG] Running query with filter...")
    filtered = agent.vector_store.query(q_text, k=5, min_similarity=0.0, metadata_filter={"style_name": "Madhubani"})
    log(f"   Filtered results: {len(filtered)}")

    assert count > 0, "Vector store should be populated"
    
    # 2. Test Madhubani (should find specific allowed claims)
    log("\n2. Testing Madhubani Retrieval...")
    inputs = {
        "mission_id": "test_phase9_01",
        "image_id": "img_madhubani",
        "craft_classifier_output": {
            "predicted_class": "Madhubani",
            "confidence_score": 0.99
        }
    }
    result = agent.execute(inputs)
    
    # Load artifact result
    import json
    with open(result["rag_retrieval_uri"], 'r') as f:
        data = json.load(f)
    
    claims = data["primary_claims"]
    log(f"   Claims retrieved: {len(claims)}")
    
    # Check for specific Madhubani content
    has_origin = any("Mithila" in c["text"] for c in claims)
    log(f"   Contains 'Mithila' (Origin): {has_origin}")
    assert has_origin, "Should retrieve origin info"

    # Check filtering (Confidence filtering)
    # The DB has valid high confidence items, so we expect results.
    # Let's verify 'aggregate_confidence' is high in all results
    low_conf = [c for c in claims if c["confidence"] < 0.75]
    log(f"   Low confidence claims (<0.75) found: {len(low_conf)}")
    assert len(low_conf) == 0, "No low confidence claims should be returned"

    log("\n3. Testing Disallowed Content (Implicit)")
    # We don't have a direct query for disallowed in this flow, 
    # but we can check if any returned claim is a disallowed one.
    # Our Loader adds "DISALLOWED CLAIM" prefix to disallowed text.
    disallowed_found = [c for c in claims if "DISALLOWED CLAIM" in c["text"]]
    log(f"   Disallowed claims returned: {len(disallowed_found)}")
    assert len(disallowed_found) == 0, "Disallowed claims should be filtered out"

    log("\n Phase 9 Verification Successful")

if __name__ == "__main__":
    test_phase9_rag()
