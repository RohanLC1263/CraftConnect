"""
LLM Router - Implements ordered fallback chain for LLM backends

Fallback Order: Gemini → Groq → Ollama → Mock
Ensures missions never fail due to LLM unavailability
"""

import logging
import time
from typing import Tuple, Optional, Dict
from .base_backend import LLMBackend
from .gemini_backend import GeminiBackend
from .groq_backend import GroqBackend
from .ollama_backend import OllamaBackend
from .mock_backend import MockBackend

logger = logging.getLogger(__name__)

# Issue 19: Circuit breaker cooldown (seconds)
BACKEND_COOLDOWN_SECONDS = 60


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
        
        # Issue 19: Track backend failure cooldowns
        self._backend_cooldowns: Dict[str, float] = {}
        
        logger.info("LLMRouter initialized with 4 backends")
    
    def _is_in_cooldown(self, backend_name: str) -> bool:
        """Check if backend is in cooldown period after failure"""
        if backend_name not in self._backend_cooldowns:
            return False
        cooldown_until = self._backend_cooldowns[backend_name]
        if time.time() < cooldown_until:
            return True
        # Cooldown expired, remove entry
        del self._backend_cooldowns[backend_name]
        return False
    
    def _set_cooldown(self, backend_name: str):
        """Set cooldown for a failed backend"""
        self._backend_cooldowns[backend_name] = time.time() + BACKEND_COOLDOWN_SECONDS
        logger.warning(f"Backend {backend_name} in cooldown for {BACKEND_COOLDOWN_SECONDS}s")
    
    def get_backend(self) -> Tuple[LLMBackend, str, Optional[str]]:
        """
        Get first available backend from fallback chain.
        
        Returns:
            (backend, backend_name, fallback_reason)
            
        CRITICAL: Always returns a backend (Mock as last resort)
        """
        # Try Groq (Primary - switched due to Gemini quota exhaustion)
        if not self._is_in_cooldown("groq") and self.backends["groq"].health_check():
            logger.info("Using Groq backend (primary)")
            return self.backends["groq"], "groq", None
        else:
            logger.warning("Groq unavailable or in cooldown, trying Gemini...")
        
        # Try Gemini (Fallback)
        if not self._is_in_cooldown("gemini") and self.backends["gemini"].health_check():
            logger.info("Using Gemini backend (Groq fallback)")
            return self.backends["gemini"], "gemini", "groq_unavailable"
        else:
            logger.warning("Gemini unavailable or in cooldown, trying Ollama...")
        
        # Try Ollama (Optional - fast fail)
        if not self._is_in_cooldown("ollama") and self.backends["ollama"].health_check():
            logger.info("Using Ollama backend (Groq+Gemini fallback)")
            return self.backends["ollama"], "ollama", "groq_gemini_unavailable"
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
            if backend_name == "groq":
                # Try Gemini
                logger.warning(f"Groq failed with {error_type}, attempting Gemini fallback...")
                if not self._is_in_cooldown("gemini") and self.backends["gemini"].health_check():
                    logger.info("Gemini health check passed, generating...")
                    response = self.backends["gemini"].generate(prompt, max_tokens, temperature)
                    if response["status"] == "SUCCESS":
                        logger.info("✓ Gemini fallback successful!")
                        return response, "gemini", fallback_reason
                    else:
                        logger.warning(f"Gemini also failed: {response.get('error_type')}")
                
                # Try Ollama
                logger.warning("Attempting Ollama fallback...")
                if not self._is_in_cooldown("ollama") and self.backends["ollama"].health_check():
                    logger.info("Ollama health check passed, generating...")
                    response = self.backends["ollama"].generate(prompt, max_tokens, temperature)
                    if response["status"] == "SUCCESS":
                        logger.info("✓ Ollama fallback successful!")
                        return response, "ollama", fallback_reason
                    else:
                        logger.warning(f"Ollama also failed: {response.get('error_type')}")
            
            elif backend_name == "gemini":
                # Try Ollama (Groq already tried as primary)
                logger.warning("Attempting Ollama fallback...")
                if not self._is_in_cooldown("ollama") and self.backends["ollama"].health_check():
                    logger.info("Ollama health check passed, generating...")
                    response = self.backends["ollama"].generate(prompt, max_tokens, temperature)
                    if response["status"] == "SUCCESS":
                        logger.info("✓ Ollama fallback successful!")
                        return response, "ollama", fallback_reason
                    else:
                        logger.warning(f"Ollama also failed: {response.get('error_type')}")
            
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
