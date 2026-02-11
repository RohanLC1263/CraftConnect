"""
ExplanationAgent - Read-only explanation and confidence tools

This agent helps artisans understand AI-generated English content
without modifying the original text.

Features:
1. "Explain this" - Simple explanation in Hindi/Kannada
2. "Read this aloud" - TTS for content
3. "Is this safe to send?" - Tone and risk analysis

CRITICAL: This agent is READ-ONLY. It must NEVER modify source content.
"""

import logging
from typing import Dict, Any, Optional
from app.agents.base_agent import BaseAgent
from app.llm_backends.llm_router import LLMRouter

logger = logging.getLogger(__name__)


# ============================================================================
# EXPLANATION PROMPTS (LOCKED)
# ============================================================================

EXPLAIN_PROMPT = """You are helping an artisan understand an English text.
The artisan is not fluent in English and needs a simple, clear explanation.

Text to explain:
"{text}"

Instructions:
1. Explain what this text means in simple {target_language}
2. Use everyday words, avoid technical jargon
3. Be reassuring and supportive in tone
4. Keep the explanation brief (2-3 sentences)
5. Do NOT translate word-for-word, explain the meaning

Respond ONLY with the explanation in {target_language}. No English."""

SAFETY_CHECK_PROMPT = """You are a message safety advisor helping an artisan understand if their message is appropriate to send to a customer.

Message to analyze:
"{text}"

Analyze and respond in {target_language} with:

1. TONE: Is this polite and professional? (हाँ/नहीं or ಹೌದು/ಇಲ್ಲ)
2. PROMISES: What commitments does this make? (price, delivery time, quality, etc.)
3. RISKS: Any concerning phrases that might cause problems?
4. VERDICT: Safe to send? (✅ Safe / ⚠️ Review needed / ❌ Not recommended)

Keep the response brief and reassuring. Use simple {target_language}."""


class ExplanationAgent(BaseAgent):
    """
    Read-only agent for explaining AI-generated content to artisans.
    
    This agent NEVER modifies the source content - it only produces
    explanations and analysis in the artisan's preferred language.
    """
    
    def __init__(self, llm_router: Optional[LLMRouter] = None):
        super().__init__(name="ExplanationAgent")
        self.llm_router = llm_router or LLMRouter()
        self.agent_name = "ExplanationAgent"
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute explanation action.
        
        inputs:
            action: str - "explain" | "safety_check"
            text: str - Text to analyze (READ-ONLY)
            target_language: str - "Hindi" | "Kannada"
        
        Returns:
            explanation: str - The explanation/analysis
            action: str - Action performed
            source_text: str - Original text (unchanged)
        """
        action = inputs.get("action", "explain")
        text = inputs.get("text", "")
        target_language = inputs.get("target_language", "Hindi")
        
        if not text:
            return {
                "error": "No text provided",
                "action": action,
                "source_text": ""
            }
        
        try:
            if action == "explain":
                result = await self._explain(text, target_language)
            elif action == "safety_check":
                result = await self._safety_check(text, target_language)
            else:
                result = {"error": f"Unknown action: {action}"}
            
            return {
                **result,
                "action": action,
                "source_text": text,  # Always return source unchanged
                "target_language": target_language
            }
            
        except Exception as e:
            logger.error(f"ExplanationAgent error: {e}")
            return {
                "error": str(e),
                "action": action,
                "source_text": text
            }
    
    async def _explain(self, text: str, target_language: str) -> Dict[str, Any]:
        """Generate simple explanation in target language."""
        prompt = EXPLAIN_PROMPT.format(text=text, target_language=target_language)
        
        response = await self.llm_router.generate(
            prompt=prompt,
            temperature=0.3,
            max_tokens=300
        )
        
        return {
            "explanation": response.get("text", ""),
            "success": True
        }
    
    async def _safety_check(self, text: str, target_language: str) -> Dict[str, Any]:
        """Analyze message for tone, promises, and risks."""
        prompt = SAFETY_CHECK_PROMPT.format(text=text, target_language=target_language)
        
        response = await self.llm_router.generate(
            prompt=prompt,
            temperature=0.2,
            max_tokens=400
        )
        
        return {
            "analysis": response.get("text", ""),
            "success": True
        }
