"""
Gemini Backend - Primary LLM provider using Google Gemini API

Priority: 1 (Primary)
Fallback trigger: Quota exceeded, API key missing, service unavailable
"""

import logging
import time
import os
from typing import Dict, Any
from .base_backend import LLMBackend

logger = logging.getLogger(__name__)


class GeminiBackend(LLMBackend):
    """
    Google Gemini API backend.
    
    Uses google-generativeai SDK for text generation.
    Handles quota exceeded errors gracefully.
    """
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model_name = os.getenv("GEMINI_MODEL") or "gemini-1.5-pro"  # Switched to Pro for better quality/quota
        self.model_candidates = [
            self.model_name,
            "gemini-2.5-pro",
            "gemini-1.5-pro",
            "gemini-1.5-pro-latest",
            "gemini-2.5-flash",
            "gemini-pro-latest",
            "gemini-1.5-flash",
            "gemini-pro",
        ]
        self.client = None
        self._genai = None
        
        if self.api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self._genai = genai
            except Exception as e:
                logger.warning(f"Failed to import/configure google.generativeai: {e}")
                self.client = None
                return

            # Try to initialize with requested model, then fallbacks
            for candidate in self.model_candidates:
                 try:
                     self.client = genai.GenerativeModel(candidate)
                     self.model_name = candidate
                     logger.info(f"GeminiBackend initialized with model: {self.model_name}")
                     break
                 except Exception as e:
                     logger.warning(f"Failed to init model {candidate}: {e}")
            
            if not self.client:
                logger.error("All Gemini models failed to initialize")
        else:
            logger.warning("GeminiBackend: No API key provided")
    
    def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate text using Gemini API"""
        if not self.client:
            return self._error_response("NOT_CONFIGURED", "Gemini API key not configured")
        
        start_time = time.time()
        
        try:
            # Configure generation parameters
            generation_config = {
                "max_output_tokens": max_tokens,
                "temperature": temperature,
            }
            
            # Generate
            response = self.client.generate_content(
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

            # If model is not available for this API version/account, try fallback models.
            if (
                ("model" in error_str and "not found" in error_str)
                or ("not supported" in error_str)
                or ("listmodels" in error_str)
            ) and self._genai is not None:
                # Debug: list available models once
                try:
                    available = [m.name for m in self._genai.list_models() if "generateContent" in m.supported_generation_methods]
                    logger.warning(f"Gemini model '{self.model_name}' not found. Available models: {available}")
                except Exception as list_e:
                    logger.debug(f"Failed to list Gemini models: {list_e}")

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
            
            logger.error(f"Gemini generation failed: {error_type} - {e}")
            return self._error_response(error_type, str(e))
    
    def health_check(self) -> bool:
        """Fast health check for Gemini availability"""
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
