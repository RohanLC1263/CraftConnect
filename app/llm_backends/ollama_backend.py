"""
Ollama Backend - Optional local LLM provider

Priority: 3 (Optional/Future)
Non-blocking: Fast health check with 2-second timeout
Gracefully degrades if Ollama is not running
"""

import logging
import time
import os
from typing import Dict, Any
from .base_backend import LLMBackend

# Issue 56: Make requests optional to prevent ImportError
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    requests = None
    REQUESTS_AVAILABLE = False

logger = logging.getLogger(__name__)


class OllamaBackend(LLMBackend):
    """
    Ollama local LLM backend.
    
    Optional backend for local inference.
    CRITICAL: Health check must fail fast (< 2 seconds) to not block fallback chain.
    """
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model_name = "mistral:7b"
        self.generate_endpoint = f"{self.base_url}/api/generate"
        self.timeout = 2  # CRITICAL: Fast timeout for health checks
        
        logger.info(f"OllamaBackend initialized: {self.base_url}")
    
    def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate text using Ollama API"""
        start_time = time.time()
        
        try:
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }
            
            # Use longer timeout for actual generation (30s)
            response = requests.post(
                self.generate_endpoint,
                json=payload,
                timeout=30
            )
            
            if response.status_code != 200:
                return self._error_response("HTTP_ERROR", f"Status {response.status_code}")
            
            data = response.json()
            generated_text = data.get("response", "")
            
            # Calculate metrics
            latency_ms = int((time.time() - start_time) * 1000)
            tokens_used = data.get("eval_count", 0)
            
            logger.info(f"Ollama generation successful: {tokens_used} tokens, {latency_ms}ms")
            
            return {
                "text": generated_text,
                "tokens_used": tokens_used,
                "latency_ms": latency_ms,
                "status": "SUCCESS",
                "error_type": None,
                "model": self.model_name
            }
            
        except requests.exceptions.ConnectionError:
            return self._error_response("OFFLINE", "Ollama server not reachable")
        except requests.exceptions.Timeout:
            return self._error_response("TIMEOUT", "Generation timeout")
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            return self._error_response("GENERATION_ERROR", str(e))
    
    def health_check(self) -> bool:
        """
        CRITICAL: Fast, non-blocking health check with 2-second timeout.
        Must fail fast to not delay fallback chain.
        """
        try:
            # Quick ping to /api/tags endpoint
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=self.timeout  # 2 seconds max
            )
            
            if response.status_code == 200:
                logger.debug("Ollama health check: OK")
                return True
            else:
                logger.debug(f"Ollama health check failed: HTTP {response.status_code}")
                return False
                
        except requests.exceptions.Timeout:
            logger.debug("Ollama health check: timeout (not running)")
            return False
        except requests.exceptions.ConnectionError:
            logger.debug("Ollama health check: connection refused (not running)")
            return False
        except Exception as e:
            logger.debug(f"Ollama health check failed: {e}")
            return False
    
    def get_backend_name(self) -> str:
        return "ollama"
    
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
