"""
Groq Backend - Fallback LLM provider using Groq API

Priority: 2 (Fallback when Gemini fails)
Fast inference, good for fallback scenarios
"""

import logging
import time
import os
from typing import Dict, Any
from .base_backend import LLMBackend

logger = logging.getLogger(__name__)


class GroqBackend(LLMBackend):
    """
    Groq API backend for fast inference.
    
    Uses groq SDK for text generation.
    Activated when Gemini quota is exceeded.
    """
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.model_name = os.getenv("GROQ_MODEL") or "llama-3.3-70b-versatile"  # Capable default
        self.client = None
        
        logger.info(f"GroqBackend initializing... API key present: {bool(self.api_key)}")
        
        if self.api_key:
            try:
                logger.info("Attempting to import Groq SDK...")
                from groq import AsyncGroq
                logger.info("Groq SDK imported successfully, creating client...")
                self.client = AsyncGroq(api_key=self.api_key)
                logger.info(f"✓ GroqBackend initialized successfully with model: {self.model_name}")
            except Exception as e:
                logger.error(f"✗ GroqBackend init failed: {e}", exc_info=True)
                self.client = None
        else:
            logger.warning("✗ GroqBackend: No API key provided (GROQ_API_KEY not set)")
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate text using Groq API (Async)"""
        if not self.client:
            return self._error_response("NOT_CONFIGURED", "Groq API key not configured")
        
        start_time = time.time()
        
        try:
            # Generate using chat completion format
            response = await self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            # Extract text
            generated_text = response.choices[0].message.content
            
            # Calculate metrics
            latency_ms = int((time.time() - start_time) * 1000)
            tokens_used = response.usage.total_tokens if hasattr(response, 'usage') else 0
            
            logger.info(f"Groq generation successful: {tokens_used} tokens, {latency_ms}ms")
            
            return {
                "text": generated_text,
                "tokens_used": tokens_used,
                "latency_ms": latency_ms,
                "status": "SUCCESS",
                "error_type": None,
                "model": self.model_name
            }
            
        except Exception as e:
            error_str = str(e).lower()
            
            # Classify error type
            if "rate limit" in error_str or "429" in error_str:
                error_type = "RATE_LIMIT"
            elif "api key" in error_str or "401" in error_str:
                error_type = "AUTH_ERROR"
            elif "timeout" in error_str:
                error_type = "TIMEOUT"
            else:
                error_type = "GENERATION_ERROR"
            
            logger.error(f"Groq generation failed: {error_type} - {e}")
            return self._error_response(error_type, str(e))
    
    async def health_check(self) -> bool:
        """Fast health check for Groq availability (Async)"""
        return self.client is not None
    
    def get_backend_name(self) -> str:
        return "groq"
    
    def _error_response(self, error_type: str, message: str) -> Dict[str, Any]:
        """Build error response"""
        return {
            "text": "",
            "tokens_used": 0,
            "latency_ms": 0,
            "status": "ERROR",
            "error_type": error_type,
            "error_message": message,
            "model": self.model_name
        }
