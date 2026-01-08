"""
LEGACY VISION AGENT REMOVED

VisionAgent (Gemini Vision) has been removed.
The system now uses CraftClassifierAgent (ViT model) for image classification.

If you see this error, the system is using the correct architecture via MissionOrchestratorAgent.
"""

class VisionAgent:
    def __init__(self, *args, **kwargs):
        raise RuntimeError(
            "Legacy VisionAgent (Gemini Vision) has been removed. "
            "System now uses CraftClassifierAgent (ViT) via MissionOrchestratorAgent."
        )
