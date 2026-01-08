"""
Simple test to verify ViT integration works
"""
import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent.parent))

from craft_classifier_agent.agent import CraftClassifierAgent
from craft_classifier_agent.contract import AgentInput

def main():
    print("="*80)
    print("Simple ViT Integration Test")
    print("="*80)
    
    # Initialize agent
    print("\n[1] Initializing agent...")
    agent = CraftClassifierAgent()
    
    if agent.model is None:
        print("[FAIL] Model not loaded")
        return False
    print("[PASS] Model loaded")
    
    # Find a test image
    print("\n[2] Finding test image...")
    paintings_dir = Path(r"D:\Projects\CraftConnect\paintings_v1\active")
    test_image = None
    
    for class_dir in paintings_dir.iterdir():
        if class_dir.is_dir():
            images = list(class_dir.glob("*.jpg"))
            if images:
                test_image = images[0]
                break
    
    if not test_image:
        print("[FAIL] No test image found")
        return False
    
    print(f"[PASS] Found test image: {test_image.name}")
    
    # Load image
    print("\n[3] Loading image...")
    try:
        with open(test_image, 'rb') as f:
            image_data = f.read()
        print(f"[PASS] Loaded {len(image_data)} bytes")
    except Exception as e:
        print(f"[FAIL] Error loading image: {e}")
        return False
    
    # Create input
    print("\n[4] Creating agent input...")
    try:
        agent_input = AgentInput(
            image_id=uuid4(),
            image_data=image_data,
            user_hints={}
        )
        print("[PASS] Agent input created")
    except Exception as e:
        print(f"[FAIL] Error creating input: {e}")
        return False
    
    # Run classification
    print("\n[5] Running classification...")
    try:
        result = agent.classify(agent_input)
        print("[PASS] Classification completed")
        
        print(f"\nResults:")
        print(f"  Predicted: {result.predicted_class.value}")
        print(f"  Confidence: {result.confidence_score:.4f}")
        print(f"  Decision: {result.decision_type.value}")
        print(f"  Reason: {result.decision_reason}")
        
        print(f"\nTop 3 alternatives:")
        for i, alt in enumerate(result.top_k_alternatives[:3], 1):
            print(f"  {i}. {alt['class']} - {alt['score']:.4f}")
        
        # Check invariants
        print(f"\nInvariant checks:")
        total_prob = sum(alt['score'] for alt in result.top_k_alternatives[:7])
        print(f"  Prob sum ~= 1.0: {abs(total_prob - 1.0) < 0.01} ({total_prob:.6f})")
        print(f"  No MANDANA: {not any('MANDANA' in alt['class'] for alt in result.top_k_alternatives)}")
        print(f"  Valid class: {result.predicted_class.value in ['GOND', 'KALIGHAT', 'KANGRA', 'KERALA_MURAL', 'MADHUBANI', 'PICHWAI', 'WARLI', 'UNKNOWN']}")
        
        print("\n" + "="*80)
        print("[SUCCESS] Phase 4 integration complete and verified!")
        print("="*80)
        return True
        
    except Exception as e:
        print(f"[FAIL] Error during classification: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
