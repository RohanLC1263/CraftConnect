"""
LLM Backend System - Unified interface for multiple LLM providers

Implements ordered fallback chain: Gemini → Groq → Ollama → Mock
Ensures missions never fail due to LLM unavailability.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class LLMBackend(ABC):
    """
    Abstract base class for all LLM backends.
    
    All backends must implement:
    - generate(): Text generation with structured response
    - health_check(): Fast, non-blocking availability check
    """
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate text from prompt (Async).
        
        Returns:
            {
                "text": str,              # Generated text
                "tokens_used": int,       # Tokens consumed
                "latency_ms": int,        # Generation time
                "status": str,            # "SUCCESS" | "ERROR"
                "error_type": str | None, # Error classification
                "model": str              # Model identifier
            }
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """
        Fast, non-blocking health check (Async).
        
        Returns:
            True if backend is available, False otherwise
            
        CRITICAL: Must fail fast (< 2 seconds timeout)
        """
        pass
    
    @abstractmethod
    def get_backend_name(self) -> str:
        """Return backend identifier for logging"""
        pass
