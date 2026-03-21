import random
from typing import Dict
from .contract import AgentInput, AgentOutput, CraftClass, DecisionType
from .exceptions import LowResolutionError, InvalidImageError
from .validators import (
    validate_image_format, 
    validate_image_resolution, 
    validate_user_hints
)
from .decision_policy import apply_decision_policy

class CraftClassifierAgent:
    """
    Single Source of Truth for visual craft classification.
    Wraps the ViT model with governance logic.
    """
    
    def __init__(self):
        self.model = None
        try:
            from .model_loader import ViTModelWrapper
            self.model = ViTModelWrapper()
            print("CraftClassifierAgent: Loaded Real ViT Model.")
        except ImportError:
            print("CraftClassifierAgent: Model loader not found.")
        except FileNotFoundError:
            print("CraftClassifierAgent: Trained model artifacts not found. Using STUB.")
        except Exception as e:
            print(f"CraftClassifierAgent: Error loading model: {e}. Using STUB.")

    def _predict_proba_real(self, image) -> Dict[CraftClass, float]:
        """Real inference using loaded ViT model."""
        return self.model.predict(image)

    def _predict_proba_stub(self, image) -> Dict[CraftClass, float]:
        """
        STUB: Simulates a model prediction with DETERMINISTIC behavior.
        Used only if real model is missing.
        Same image bytes → same predicted class.
        """
        import hashlib
        from io import BytesIO
        
        # Get deterministic hash from image bytes
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        image_bytes = buffer.getvalue()
        hash_val = int(hashlib.md5(image_bytes).hexdigest(), 16)
        
        # Deterministic class selection
        classes = [c for c in CraftClass if c != CraftClass.UNKNOWN]
        scores = {c: 0.02 for c in classes}
        winner = classes[hash_val % len(classes)]
        scores[winner] = 0.88 
        return scores

    async def classify(self, input_data: AgentInput) -> AgentOutput:
        """
        Main entry point for classification (Async).
        1. Validate
        2. Infer (Real or Stub) - in thread pool to avoid blocking
        3. Decide
        """
        import asyncio
        
        # 1. Validation
        image = validate_image_format(input_data.image_data)
        validate_image_resolution(image)
        hints = validate_user_hints(input_data.user_hints)

        # 2. Inference (Run in thread pool to avoid blocking event loop)
        if self.model:
            probabilities = await asyncio.to_thread(self._predict_proba_real, image)
        else:
            probabilities = await asyncio.to_thread(self._predict_proba_stub, image)
        
        # Sort classes by probability
        sorted_probs = sorted(
            probabilities.items(), 
            key=lambda item: item[1], 
            reverse=True
        )
        
        top_1_class, top_1_conf = sorted_probs[0]
        top_2_class, top_2_conf = sorted_probs[1]
        
        # Prepare "top_k_alternatives"
        top_k = [
            {"class": c.value, "score": s} 
            for c, s in sorted_probs[:3]
        ]
        
        # 3. Policy Application
        decision, reason = apply_decision_policy(
            predicted_class=top_1_class, 
            confidence=top_1_conf, 
            top_2_confidence=top_2_conf
        )
        
        # Handling Rejection Override
        final_class = top_1_class
        if decision == DecisionType.REJECT_UNCERTAIN:
            final_class = CraftClass.UNKNOWN

        # Mandana / OOD Guard
        # If the stub/model somehow predicted MANDANA (if we didn't remove it from Enum),
        # we would block it here. But Mandana is not in CraftClass Enum.
        
        return AgentOutput(
            image_id=input_data.image_id,
            predicted_class=final_class,
            confidence_score=top_1_conf,
            top_k_alternatives=top_k,
            decision_type=decision,
            decision_reason=reason
        )
