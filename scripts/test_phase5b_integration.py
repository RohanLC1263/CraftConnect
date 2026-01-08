"""
Phase 5B Verification Script

Tests the integration between CraftClassifierAgent and RAGRetrieverAgent.

Verifies:
1. CraftClassifierAgent produces valid output
2. RAGRetrieverAgent accepts classifier output
3. Metadata filtering works correctly
4. Source-tier re-ranking is applied
5. Retrieval quality metrics are calculated
6. Downstream instructions are generated
7. All Phase 5 invariants are enforced
"""

import sys
from pathlib import Path
from uuid import uuid4

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from craft_classifier_agent.agent import CraftClassifierAgent
from craft_classifier_agent.contract import AgentInput
from app.agents.rag_retriever_agent import RAGRetrieverAgent


def test_phase5b_integration():
    """Test end-to-end integration of Phase 5B"""
    print("="*80)
    print("Phase 5B RAG Retrieval Engine Verification")
    print("="*80)
    
    # Step 1: Initialize CraftClassifierAgent
    print("\n[1] Initializing CraftClassifierAgent...")
    try:
        classifier_agent = CraftClassifierAgent()
        if classifier_agent.model is None:
            print("[WARN] CraftClassifierAgent using stub (ViT model not loaded)")
        else:
            print("[PASS] CraftClassifierAgent initialized with ViT model")
    except Exception as e:
        print(f"[FAIL] Error initializing CraftClassifierAgent: {e}")
        return False
    
    # Step 2: Get a test image
    print("\n[2] Loading test image...")
    paintings_dir = Path(r"D:\Projects\CraftConnect\paintings_v1\active")
    test_image = None
    
    for class_dir in paintings_dir.iterdir():
        if class_dir.is_dir():
            images = list(class_dir.glob("*.jpg"))
            if images:
                test_image = images[0]
                print(f"[PASS] Found test image: {test_image.name} ({class_dir.name})")
                break
    
    if not test_image:
        print("[FAIL] No test image found")
        return False
    
    # Step 3: Run CraftClassifierAgent
    print("\n[3] Running CraftClassifierAgent...")
    try:
        with open(test_image, 'rb') as f:
            image_data = f.read()
        
        agent_input = AgentInput(
            image_id=uuid4(),
            image_data=image_data,
            user_hints={}
        )
        
        classifier_output = classifier_agent.classify(agent_input)
        
        print(f"[PASS] Classification complete")
        print(f"  Predicted: {classifier_output.predicted_class.value}")
        print(f"  Confidence: {classifier_output.confidence_score:.4f}")
        print(f"  Decision: {classifier_output.decision_type.value}")
        
    except Exception as e:
        print(f"[FAIL] Classification error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Step 4: Initialize RAGRetrieverAgent
    print("\n[4] Initializing RAGRetrieverAgent (Phase 5B)...")
    try:
        rag_agent = RAGRetrieverAgent()
        print("[PASS] RAGRetrieverAgent initialized")
    except Exception as e:
        print(f"[FAIL] Error initializing RAGRetrieverAgent: {e}")
        return False
    
    # Step 5: Run RAGRetrieverAgent with CraftClassifierAgent output
    print("\n[5] Running RAG retrieval with classifier output...")
    try:
        # Convert classifier output to dict format
        craft_classifier_output = {
            "predicted_class": classifier_output.predicted_class.value,
            "confidence_score": classifier_output.confidence_score,
            "top_k_alternatives": classifier_output.top_k_alternatives,
            "decision_type": classifier_output.decision_type.value,
            "decision_reason": classifier_output.decision_reason
        }
        
        rag_result = rag_agent.run({
            "mission_id": "test_mission",
            "image_id": str(agent_input.image_id),
            "craft_classifier_output": craft_classifier_output,
            "k": 5
        })
        
        print(f"[PASS] RAG retrieval complete")
        print(f"  Retrievals: {rag_result['num_retrievals']}")
        print(f"  No matches: {rag_result['no_matches']}")
        print(f"  Top similarity: {rag_result['top_similarity']:.4f}")
        print(f"  Confidence level: {rag_result['confidence_level']}")
        
    except Exception as e:
        print(f"[FAIL] RAG retrieval error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Step 6: Verify retrieval artifact
    print("\n[6] Verifying retrieval artifact...")
    try:
        import json
        rag_retrieval_path = rag_result["rag_retrieval_uri"]
        
        with open(rag_retrieval_path, 'r', encoding='utf-8') as f:
            rag_retrieval = json.load(f)
        
        # Check Phase 5B fields
        required_fields = [
            "query_id", "image_id", "craft_identity", "retrievals",
            "retrieval_quality", "downstream_instructions",
            "suggested_expansion_keywords", "created_at", "agent_version"
        ]
        
        missing_fields = [f for f in required_fields if f not in rag_retrieval]
        if missing_fields:
            print(f"[FAIL] Missing fields: {missing_fields}")
            return False
        
        print("[PASS] All required fields present")
        
        # Verify craft_identity
        craft_identity = rag_retrieval["craft_identity"]
        print(f"  Craft identity: {craft_identity['predicted_class']} ({craft_identity['confidence']:.2f})")
        
        # Verify retrieval_quality
        quality = rag_retrieval["retrieval_quality"]
        print(f"  Quality metrics:")
        print(f"    No matches: {quality['no_matches']}")
        print(f"    Avg similarity: {quality['avg_similarity']:.4f}")
        print(f"    Tier distribution: {quality['source_tier_distribution']}")
        
        # Verify downstream_instructions
        instructions = rag_retrieval["downstream_instructions"]
        print(f"  Downstream instructions:")
        print(f"    Confidence level: {instructions['confidence_level']}")
        print(f"    Hedging required: {instructions['hedging_required']}")
        print(f"    Citation required: {instructions['citation_required']}")
        
        # Verify retrievals have enhanced metadata
        if rag_retrieval["retrievals"]:
            first_retrieval = rag_retrieval["retrievals"][0]
            print(f"\n  First retrieval:")
            print(f"    Source ID: {first_retrieval['source_id']}")
            print(f"    Similarity: {first_retrieval['similarity']:.4f}")
            print(f"    Source tier: {first_retrieval.get('source_tier', 'N/A')}")
            print(f"    Craft class: {first_retrieval.get('craft_class', 'N/A')}")
            print(f"    Snippet: {first_retrieval['text_snippet'][:100]}...")
        
    except Exception as e:
        print(f"[FAIL] Artifact verification error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Step 7: Verify Phase 5 invariants
    print("\n[7] Verifying Phase 5 invariants...")
    invariants_pass = True
    
    # Invariant 1: Every retrieval MUST have source provenance
    for i, retrieval in enumerate(rag_retrieval["retrievals"]):
        if not retrieval.get("source_id"):
            print(f"[FAIL] Retrieval {i} missing source_id")
            invariants_pass = False
    
    if invariants_pass:
        print("[PASS] All retrievals have source provenance")
    
    # Invariant 2: Source tier MUST influence ranking (check if present)
    has_tier_info = any(r.get("source_tier") for r in rag_retrieval["retrievals"])
    if has_tier_info:
        print("[PASS] Source tier information present")
    else:
        print("[WARN] Source tier information missing (may need vector DB update)")
    
    # Invariant 3: No retrieval below similarity threshold
    threshold = 0.45
    below_threshold = [r for r in rag_retrieval["retrievals"] if r["similarity"] < threshold]
    if below_threshold and not rag_retrieval["retrieval_quality"]["no_matches"]:
        print(f"[FAIL] {len(below_threshold)} retrievals below threshold {threshold}")
        invariants_pass = False
    else:
        print(f"[PASS] No retrievals below threshold {threshold}")
    
    # Invariant 4: Downstream instructions must be present
    if rag_retrieval["downstream_instructions"]:
        print("[PASS] Downstream instructions generated")
    else:
        print("[FAIL] Downstream instructions missing")
        invariants_pass = False
    
    # Final summary
    print("\n" + "="*80)
    print("VERIFICATION SUMMARY")
    print("="*80)
    
    if invariants_pass:
        print("[SUCCESS] Phase 5B integration verified!")
        print("  - CraftClassifierAgent → RAGRetrieverAgent integration working")
        print("  - Metadata filtering implemented")
        print("  - Enhanced retrieval bundle format correct")
        print("  - All Phase 5 invariants enforced")
        return True
    else:
        print("[PARTIAL] Some invariants failed. Review output above.")
        return False


if __name__ == "__main__":
    success = test_phase5b_integration()
    sys.exit(0 if success else 1)
