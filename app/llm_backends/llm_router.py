"""
LLM Router - Implements ordered fallback chain for LLM backends

Fallback Order: Gemini → Groq → Ollama → Mock
Ensures missions never fail due to LLM unavailability
"""

import logging
from typing import Tuple, Optional
from .base_backend import LLMBackend
from .gemini_backend import GeminiBackend
from .groq_backend import GroqBackend
from .ollama_backend import OllamaBackend
from .mock_backend import MockBackend

logger = logging.getLogger(__name__)


class LLMRouter:
    """
    Routes LLM requests through ordered fallback chain.
    
    Priority Order (LOCKED):
    1. Gemini (Primary)
    2. Groq (Fallback when Gemini quota exceeded)
    3. Ollama (Optional/Future - not required)
    4. Mock (Last resort - always succeeds)
    """
    
    def __init__(self):
        """Initialize all backends"""
        self.backends = {
            "gemini": GeminiBackend(),
            "groq": GroqBackend(),
            "ollama": OllamaBackend(),
            "mock": MockBackend()
        }
        
        logger.info("LLMRouter initialized with 4 backends")
    
    def get_backend(self) -> Tuple[LLMBackend, str, Optional[str]]:
        """
        Get first available backend from fallback chain.
        
        Returns:
            (backend, backend_name, fallback_reason)
            
        CRITICAL: Always returns a backend (Mock as last resort)
        """
        # Try Gemini (Primary)
        if self.backends["gemini"].health_check():
            logger.info("Using Gemini backend (primary)")
            return self.backends["gemini"], "gemini", None
        else:
            logger.warning("Gemini unavailable, trying Groq...")
        
        # Try Groq (Fallback)
        if self.backends["groq"].health_check():
            logger.info("Using Groq backend (Gemini fallback)")
            return self.backends["groq"], "groq", "gemini_unavailable"
        else:
            logger.warning("Groq unavailable, trying Ollama...")
        
        # Try Ollama (Optional - fast fail)
        if self.backends["ollama"].health_check():
            logger.info("Using Ollama backend (Gemini+Groq fallback)")
            return self.backends["ollama"], "ollama", "gemini_groq_unavailable"
        else:
            logger.warning("Ollama unavailable, using Mock backend...")
        
        # Mock (Last Resort - Always succeeds)
        logger.warning("Using Mock backend (TEST ONLY - all real LLM backends unavailable)")
        return self.backends["mock"], "mock", "all_llms_unavailable"
    
    def generate_with_fallback(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.3
    ) -> Tuple[dict, str, Optional[str]]:
        """
        Generate text with automatic fallback on errors.
        
        Returns:
            (llm_response, backend_used, fallback_reason)
            
        CRITICAL: Always succeeds (Mock backend as last resort)
        """
        # Get initial backend
        backend, backend_name, initial_fallback_reason = self.get_backend()
        
        # Try generation
        response = backend.generate(prompt, max_tokens, temperature)
        
        # If primary backend fails, try fallback chain
        if response["status"] == "ERROR":
            logger.warning(f"{backend_name} generation failed: {response.get('error_type')}")
            
            # Determine fallback reason
            error_type = response.get("error_type", "unknown")
            if "QUOTA" in error_type:
                fallback_reason = "quota_exceeded"
            elif "NOT_CONFIGURED" in error_type:
                fallback_reason = "not_configured"
            else:
                fallback_reason = "service_unavailable"
            
            # Try next backend in chain
            if backend_name == "gemini":
                # Try Groq
                if self.backends["groq"].health_check():
                    logger.info("Falling back to Groq...")
                    response = self.backends["groq"].generate(prompt, max_tokens, temperature)
                    if response["status"] == "SUCCESS":
                        return response, "groq", fallback_reason
                
                # Try Ollama
                if self.backends["ollama"].health_check():
                    logger.info("Falling back to Ollama...")
                    response = self.backends["ollama"].generate(prompt, max_tokens, temperature)
                    if response["status"] == "SUCCESS":
                        return response, "ollama", fallback_reason
            
            elif backend_name == "groq":
                # Try Ollama
                if self.backends["ollama"].health_check():
                    logger.info("Falling back to Ollama...")
                    response = self.backends["ollama"].generate(prompt, max_tokens, temperature)
                    if response["status"] == "SUCCESS":
                        return response, "ollama", fallback_reason
            
            # Last resort: Mock
            logger.warning("All real LLMs failed, using Mock backend (TEST ONLY)...")
            response = self.backends["mock"].generate(prompt, max_tokens, temperature)
            return response, "mock", "all_llms_failed"
        
        # Success on first try
        return response, backend_name, initial_fallback_reason
