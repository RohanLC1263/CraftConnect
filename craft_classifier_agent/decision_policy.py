from .contract import CraftClass, DecisionType

# --- Threshold Configuration (Frozen v1.0.0) ---

STRICT_THRESHOLD = 0.85
STRICT_MARGIN = 0.15

LENIENT_THRESHOLD = 0.70
MODERATE_THRESHOLD = 0.75

REJECT_THRESHOLD = 0.40

# Class Groupings
STRICT_GROUP = {
    CraftClass.WARLI, 
    CraftClass.GOND, 
    CraftClass.MADHUBANI
}

LENIENT_GROUP = {
    CraftClass.KALIGHAT, 
    CraftClass.PICHWAI, 
    CraftClass.KERALA_MURAL
}

MODERATE_GROUP = {
    CraftClass.KANGRA
}

def apply_decision_policy(
    predicted_class: CraftClass, 
    confidence: float, 
    top_2_confidence: float
) -> tuple[DecisionType, str]:
    """
    Determines the governance decision based on class, confidence, and margin.
    Returns: (DecisionType, decision_reason)
    """

    # 1. Global Rejection
    if confidence < REJECT_THRESHOLD:
        return (
            DecisionType.REJECT_UNCERTAIN, 
            f"Confidence {confidence:.2f} below reject threshold {REJECT_THRESHOLD}"
        )

    margin = confidence - top_2_confidence
    reason_parts = []
    
    # 2. Strict Group Policy
    if predicted_class in STRICT_GROUP:
        required_threshold = STRICT_THRESHOLD
        required_margin = STRICT_MARGIN
        
        reason_parts.append(f"Strict Class ({predicted_class})")
        
        if confidence >= required_threshold and margin >= required_margin:
            return (
                DecisionType.AUTO_ACCEPT, 
                f"{predicted_class} passed strict threshold ({confidence:.2f} >= {required_threshold}) and margin ({margin:.2f} >= {required_margin})"
            )
        else:
            reason = f"Strict criteria not met: Conf {confidence:.2f}/{required_threshold}, Margin {margin:.2f}/{required_margin}"
            return (DecisionType.REQUIRE_USER_CONFIRMATION, reason)

    # 3. Lenient Group Policy
    elif predicted_class in LENIENT_GROUP:
        required_threshold = LENIENT_THRESHOLD
        
        if confidence >= required_threshold:
            return (
                DecisionType.AUTO_ACCEPT, 
                f"{predicted_class} passed lenient threshold ({confidence:.2f} >= {required_threshold})"
            )
        else:
             return (
                DecisionType.REQUIRE_USER_CONFIRMATION, 
                f"Confidence {confidence:.2f} below lenient {required_threshold}"
            )

    # 4. Moderate Group Policy
    elif predicted_class in MODERATE_GROUP:
        required_threshold = MODERATE_THRESHOLD
        if confidence >= required_threshold:
             return (
                DecisionType.AUTO_ACCEPT, 
                f"{predicted_class} passed moderate threshold ({confidence:.2f} >= {required_threshold})"
            )
        else:
             return (
                DecisionType.REQUIRE_USER_CONFIRMATION, 
                f"Confidence {confidence:.2f} below moderate {required_threshold}"
            )

    # Fallback (Should typically not happen if all classes covered)
    return (
        DecisionType.REQUIRE_USER_CONFIRMATION, 
        f"Class {predicted_class} fell through decision logic logic"
    )
