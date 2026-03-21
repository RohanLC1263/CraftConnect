"""
Gemini Backend - Primary LLM provider using Google Gemini API

Priority: 1 (Primary)
Fallback trigger: Quota exceeded, API key missing, service unavailable
"""

import logging
import time
import os
import asyncio
from typing import Dict, Any
from .base_backend import LLMBackend

logger = logging.getLogger(__name__)


class GeminiBackend(LLMBackend):
    """Google Gemini LLM Backend implementation"""
    
    def __init__(self):
        self.client = None
        self.model_name = "gemini-1.5-flash"
        self.model_candidates = ["gemini-1.5-flash", "gemini-1.5-flash-8b", "gemini-1.0-pro"]
        self._genai = None
        
        # Initialize if API key available
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            try:
                import google.generativeai as genai
                self._genai = genai
                genai.configure(api_key=api_key)
                self.client = genai.GenerativeModel(self.model_name)
                logger.info(f"GeminiBackend initialized with model: {self.model_name}")
            except ImportError:
                logger.warning("google-generativeai not installed")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini: {e}")
        else:
            logger.warning("GEMINI_API_KEY not set, Gemini backend unavailable")

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate text using Gemini API (Async adapter)"""
        if not self.client:
            return self._error_response("NOT_CONFIGURED", "Gemini API key not configured")
        
        start_time = time.time()
        
        try:
            # Configure generation parameters
            generation_config = {
                "max_output_tokens": max_tokens,
                "temperature": temperature,
            }
            
            # Run blocking call in thread
            response = await asyncio.to_thread(
                self.client.generate_content,
                prompt,
                generation_config=generation_config
            )
            
            # Extract text
            generated_text = response.text
            
            # Calculate metrics
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Gemini doesn't return token count directly in free tier
            # Estimate: ~4 chars per token
            tokens_used = len(generated_text) // 4
            
            logger.info(f"Gemini generation successful: {tokens_used} tokens, {latency_ms}ms")
            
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

            # If model is not available, try fallback loop (also moved to thread implicitly or explicitly?)
            # Since fallbacks are rare and this is complex, we'll just wrap the whole fallback logic in a new method or just run it all in thread if possible.
            # Simpler approach: define a sync helper and run THAT in thread.
            
            return await self._run_fallback_logic(prompt, max_tokens, temperature, start_time, error_str, e)
            
    async def _run_fallback_logic(self, prompt, max_tokens, temperature, start_time, error_str, original_exception):
        """Helper to run fallback logic, potentially blocking, so we wrap it"""
        return await asyncio.to_thread(self._sync_fallback_logic, prompt, max_tokens, temperature, start_time, error_str, original_exception)

    def _sync_fallback_logic(self, prompt, max_tokens, temperature, start_time, error_str, original_exception):
        # ... logic from original generate block ...
        if (
            ("model" in error_str and "not found" in error_str)
            or ("not supported" in error_str)
            or ("listmodels" in error_str)
        ) and self._genai is not None:
             # ... copy existing fallback loop ...
             generation_config = {"max_output_tokens": max_tokens, "temperature": temperature}
             
             for candidate in self.model_candidates:
                if not candidate or candidate == self.model_name:
                    continue
                try:
                    self.client = self._genai.GenerativeModel(candidate)
                    self.model_name = candidate
                    response = self.client.generate_content(
                        prompt,
                        generation_config=generation_config
                    )
                    generated_text = response.text
                    latency_ms = int((time.time() - start_time) * 1000)
                    tokens_used = len(generated_text) // 4
                    logger.info(f"Gemini generation successful after model fallback: {self.model_name}")
                    return {
                        "text": generated_text,
                        "tokens_used": tokens_used,
                        "latency_ms": latency_ms,
                        "status": "SUCCESS",
                        "error_type": None,
                        "model": self.model_name
                    }
                except Exception:
                    continue

        # Classify error type
        if "quota" in error_str or "429" in error_str:
            error_type = "QUOTA_EXCEEDED"
        elif "api key" in error_str or "401" in error_str:
            error_type = "AUTH_ERROR"
        elif "timeout" in error_str:
            error_type = "TIMEOUT"
        else:
            error_type = "GENERATION_ERROR"
        
        logger.error(f"Gemini generation failed: {error_type} - {original_exception}")
        return self._error_response(error_type, str(original_exception))
    
    async def health_check(self) -> bool:
        """Fast health check for Gemini availability (Async)"""
        return self.client is not None
    
    def get_backend_name(self) -> str:
        return "gemini"
    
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
