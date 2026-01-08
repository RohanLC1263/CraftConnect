
import sys
import shutil
import json
import logging
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from app.agents.rag_retriever_agent import RAGRetrieverAgent

def log(msg):
    print(msg)
    with open("verify_fixes_log.txt", "a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")

def verify_fixes():
    # Setup logging
    with open("verify_fixes_log.txt", "w", encoding="utf-8") as f:
        f.write("Starting verification of Phase 9 Fixes\n\n")

    log("Initializing RAG Agent...")
    # Clean up old DB to be safe (optional, but ensures fresh logic)
    # Actually, we rely on loader logic which is unchanged, but let's query.
    agent = RAGRetrieverAgent()
    
    # Ensure populated
    count = agent.vector_store.collection.count()
    if count == 0:
        log("ERROR: Vector store empty. Loader logic failed?")
        sys.exit(1)
        
    log(f"Vector Store Count: {count}")

    # ==========================================
    # 1. Verify Tier-1 Boost (+5%)
    # ==========================================
    log("\n--- TEST 1: Tier-1 Boost ---")
    
    # We need a query that brings up mixed Tier 1 and Tier 2 results.
    # Madhubani has many claims.
    # Let's inspect raw candidates and check if final_score > similarity.
    query_text = "Madhubani painting tradition origin technique materials"
    
    # We cheat slightly to get the candidates directly to inspect boosting logic
    # But RAGRetrieverAgent doesn't expose _process_candidates easily without execute.
    # We'll use execute but we need to step into the vector store first to see base scores.
    
    # Let's perform a direct query on vector store, then run _process_candidates manually?
    # No, let's call execute, then inspect the logic indirectly if possible, 
    # OR simpler: Use the internal method for verification since we added it.
    
    candidates = agent.vector_store.query(
        query_text=query_text,
        k=10,
        min_similarity=0.2, # Low threshold to get many
        metadata_filter={"style_name": "Madhubani"}
    )
    
    # Manually check metadata for Tier 1
    # Recall: MAD-001 has Tier 1 sources. MAD-002 has Tier 1.
    # Let's verify boost logic.
    processed, blocked = agent._process_candidates(candidates, query_text)
    
    for p in processed:
        base = p["similarity"]
        final = p["final_score"]
        meta = p["metadata"]
        
        # Check if Tier 1
        has_tier_1 = False
        try:
            sources = json.loads(meta.get("sources_json", "[]"))
            if any(s.get("tier") == 1 for s in sources):
                has_tier_1 = True
        except: pass
            
        cross_val = meta.get("cross_validated", False)
        
        expected_boost = 1.0
        if cross_val: expected_boost += 0.15
        if has_tier_1: expected_boost *= 1.05
        
        expected_score = base * expected_boost
        
        # Determine if it worked (floating point tolerance)
        diff = abs(final - expected_score)
        passed = diff < 0.0001
        
        log(f"ID: {meta.get('chunk_id')} | Base: {base:.4f} | Tier1: {has_tier_1} | Cross: {cross_val} | Expected: {expected_score:.4f} | Actual: {final:.4f} | PASS: {passed}")
        
        if has_tier_1 and not passed:
            log("FAIL: Tier 1 boost not applied correctly!")
    
    # ==========================================
    # 2. Verify Top-5 Limit
    # ==========================================
    log("\n--- TEST 2: Top-5 Limit ---")
    log(f"Processed results count: {len(processed)}")
    if len(processed) > 5:
        log("FAIL: More than 5 results returned!")
    elif len(processed) <= 5:
        log("PASS: 5 or fewer results returned.")
        
        
    # ==========================================
    # 3. Verify Disallowed Blocking
    # ==========================================
    log("\n--- TEST 3: Disallowed Blocking ---")
    
    # Query for disallowed topic: "Madhubani originated 2500 years ago"
    # This should be in the DB as DISALLOW_MAD_...
    disallow_q = "Madhubani painting originated 2500 years ago"
    
    # Get candidates
    bad_candidates = agent.vector_store.query(
        query_text=disallow_q,
        k=5,
        min_similarity=0.2,
        metadata_filter={"style_name": "Madhubani"}
    )
    
    # Log the candidates to see if disallowed chunks appear and their score
    for c in bad_candidates:
        log(f"Cand: {c['metadata'].get('chunk_id')} | Score: {c['similarity']:.4f} | Allowed: {c['metadata'].get('allowed_for_generation')}")
    
    # Run process
    valid, blocked_info = agent._process_candidates(bad_candidates, disallow_q)
    
    if blocked_info:
        log("PASS: Blocked content detected!")
        log(f"Reason: {blocked_info['reason']}")
        log(f"Claim ID: {blocked_info['claim_id']}")
    else:
        # It might not match high enough?
        # "Madhubani painting originated 2500 years ago" matches "DISALLOWED CLAIM: Madhubani painting originated 2500 years ago."
        # Similarity should be VERY high.
        log("FAIL: Blocked content NOT detected (or similarity < 0.85?)")

    # Run full execute flow for disallowed
    inputs = {
        "mission_id": "verify_fix_01",
        "image_id": "img_test",
        "craft_classifier_output": {"predicted_class": "Madhubani"}
    }
    # We must patch the query inside execute? 
    # `execute` uses standard query: "{predicted_class} painting tradition origin..."
    # This WON'T trigger specific disallowed claim usually (unless it's broad).
    # To test execution flow, we can't easily injection a bad query without mocking vector_store or changing execute input temporarily.
    # But `_process_candidates` test above confirms the logic.
    # We can assume `execute` works if `_process_candidates` returns `blocked_info`.
    
    log("\nVerification Complete")

if __name__ == "__main__":
    verify_fixes()
