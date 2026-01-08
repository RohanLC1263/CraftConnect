# CraftClassifierAgent

**Version:** 1.0.0 (Scaffold)
**Status:** Implementation Phrase 2.5

## Purpose
This agent serves as the **Single Source of Truth** for identifying Indian Handicrafts. It implements the frozen governance contract defined in `craft_classifier_agent_contract.md`.

## Features
- **Strict Input Validation:** Rejects images < 224px.
- **Canonical Output:** Guaranteed to return one of the 7 approved `CraftClass` enums or `UNKNOWN`.
- **Governance Logic:** Applies class-specific confidence thresholds (e.g. 0.85 for Warli vs 0.70 for Kalighat).

## Usage
```python
from uuid import uuid4
from craft_classifier_agent import CraftClassifierAgent, AgentInput

agent = CraftClassifierAgent()

with open("sample.jpg", "rb") as f:
    img_bytes = f.read()

inp = AgentInput(
    image_id=uuid4(),
    image_data=img_bytes
)

result = agent.classify(inp)
print(result.predicted_class)  # e.g. CraftClass.WARLI
print(result.decision_type)    # e.g. DecisionType.AUTO_ACCEPT
```

## Model Status
This implementation contains a **STUB** model (`_predict_proba_stub`). It does **NOT** run a ViT or CNN yet. The logic layer is fully functional, but the predictions are simulated.

## Invariants
1. Mandana is strictly Out-Of-Distribution.
2. Sum of probabilities = 1.0.
3. Decision policy matches the frozen contract.
