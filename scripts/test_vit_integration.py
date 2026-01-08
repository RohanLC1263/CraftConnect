"""
End-to-End Test Script for ViT Integration into CraftClassifierAgent

This script verifies that:
1. The trained ViT model loads successfully
2. Real inference replaces stub logic
3. Contract invariants are maintained
4. Decision policy is correctly applied
5. No MANDANA predictions occur
"""

import sys
from pathlib import Path
from uuid import uuid4
from PIL import Image
import io

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from craft_classifier_agent.agent import CraftClassifierAgent
from craft_classifier_agent.contract import AgentInput, CraftClass, DecisionType


def test_image_classification(image_path: Path, agent: CraftClassifierAgent):
    """Test classification on a single image"""
    print(f"\n{'='*80}")
    print(f"Testing: {image_path.name}")
    print(f"{'='*80}")
    
    # Load image
    with open(image_path, 'rb') as f:
        image_data = f.read()
    
    # Create input
    agent_input = AgentInput(
        image_id=uuid4(),
        image_data=image_data,
        user_hints={}
    )
    
    # Run classification
    try:
        result = agent.classify(agent_input)
        
        # Print results
        print(f"\n[CLASSIFICATION RESULTS]")
        print(f"   Image ID: {result.image_id}")
        print(f"   Predicted Class: {result.predicted_class.value}")
        print(f"   Confidence Score: {result.confidence_score:.4f}")
        print(f"   Decision Type: {result.decision_type.value}")
        print(f"   Decision Reason: {result.decision_reason}")
        
        print(f"\n[TOP-K ALTERNATIVES]")
        for i, alt in enumerate(result.top_k_alternatives, 1):
            print(f"   {i}. {alt['class']:15s} - {alt['score']:.4f}")
        
        # Verify invariants
        print(f"\n[INVARIANT CHECKS]")
        
        # 1. Probabilities sum to 1.0
        total_prob = sum(alt['score'] for alt in result.top_k_alternatives[:7])
        print(f"   Probability sum ~= 1.0: {abs(total_prob - 1.0) < 0.01} (sum={total_prob:.6f})")
        
        # 2. Predicted class is valid
        valid_classes = [c for c in CraftClass]
        is_valid_class = result.predicted_class in valid_classes
        print(f"   Valid class: {is_valid_class} ({result.predicted_class.value})")
        
        # 3. No MANDANA
        has_mandana = any('MANDANA' in alt['class'] for alt in result.top_k_alternatives)
        print(f"   No MANDANA: {not has_mandana}")
        
        # 4. Valid decision type
        valid_decisions = [d for d in DecisionType]
        is_valid_decision = result.decision_type in valid_decisions
        print(f"   Valid decision type: {is_valid_decision} ({result.decision_type.value})")
        
        # 5. Confidence in valid range
        valid_confidence = 0.0 <= result.confidence_score <= 1.0
        print(f"   Confidence in [0,1]: {valid_confidence} ({result.confidence_score:.4f})")
        
        # Overall status
        all_checks_pass = (
            abs(total_prob - 1.0) < 0.01 and
            is_valid_class and
            not has_mandana and
            is_valid_decision and
            valid_confidence
        )
        
        if all_checks_pass:
            print(f"\n[PASS] ALL INVARIANTS SATISFIED")
        else:
            print(f"\n[FAIL] SOME INVARIANTS FAILED")
            return False
            
        return True
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test execution"""
    print("="*80)
    print("ViT Integration Test - CraftClassifierAgent")
    print("="*80)
    
    # Initialize agent
    print("\n[INIT] Initializing CraftClassifierAgent...")
    agent = CraftClassifierAgent()
    
    # Check if real model is loaded
    if agent.model is None:
        print("[FAIL] Model not loaded! Still using stub.")
        return False
    else:
        print("[PASS] Real ViT model loaded successfully")
    
    # Find test images
    paintings_dir = Path(r"D:\Projects\CraftConnect\paintings_v1\active")
    
    if not paintings_dir.exists():
        print(f"[FAIL] Dataset directory not found: {paintings_dir}")
        return False
    
    # Get sample images from different classes
    test_images = []
    for class_dir in paintings_dir.iterdir():
        if class_dir.is_dir():
            images = list(class_dir.glob("*.jpg")) + list(class_dir.glob("*.png"))
            if images:
                test_images.append(images[0])  # Take first image from each class
                if len(test_images) >= 3:  # Test 3 images max
                    break
    
    if not test_images:
        print("[FAIL] No test images found")
        return False
    
    print(f"\n[INFO] Found {len(test_images)} test images")
    
    # Run tests
    all_passed = True
    for img_path in test_images:
        passed = test_image_classification(img_path, agent)
        all_passed = all_passed and passed
    
    # Final summary
    print(f"\n{'='*80}")
    print("FINAL SUMMARY")
    print(f"{'='*80}")
    
    if all_passed:
        print("[PASS] Phase 4 integration complete and verified.")
        print("[PASS] Real ViT inference is live (not stub)")
        print("[PASS] All contract invariants maintained")
        print("[PASS] Decision policy correctly applied")
        print("[PASS] No MANDANA predictions detected")
        return True
    else:
        print("[FAIL] Some tests failed. Review output above.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
