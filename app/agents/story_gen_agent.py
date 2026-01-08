"""
LEGACY STORY GEN AGENT REMOVED

StoryGenAgent (Gemini-based) has been removed.
The system now uses StoryGenerationAgent (Ollama/Local LLM) for story generation.

If you see this error, the system is using the correct architecture via MissionOrchestratorAgent.
"""

class StoryGenAgent:
    def __init__(self, *args, **kwargs):
        raise RuntimeError(
            "Legacy StoryGenAgent (Gemini) has been removed. "
            "System now uses StoryGenerationAgent (Ollama/Local LLM) via MissionOrchestratorAgent."
        )
