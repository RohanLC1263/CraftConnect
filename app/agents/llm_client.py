"""
Ollama LLM Client - HTTP-based client for remote Mistral 7B

Connects to Ollama server running on Google Colab via HTTP.
Handles timeouts, retries, and graceful failures.
"""

import logging
import hashlib
import time
from typing import Dict, Any, Optional
import requests

logger = logging.getLogger(__name__)


import logging
import hashlib
import time
import asyncio
from typing import Dict, Any, Optional
import httpx

logger = logging.getLogger(__name__)


class OllamaLLMClient:
    """
    Async HTTP client for Ollama server running Mistral 7B
    
    Architecture: Laptop (this client) → HTTP → Colab (Ollama + Mistral)
    Uses httpx for non-blocking I/O and Connection Pooling.
    """
    
    DEFAULT_MODEL = "mistral:7b"
    DEFAULT_TIMEOUT = 30.0  # seconds
    DEFAULT_TEMPERATURE = 0.3  # Low for determinism
    MAX_RETRIES = 2
    RETRY_BACKOFF_FACTOR = 1.0
    
    def __init__(
        self,
        base_url: str,
        model: str = DEFAULT_MODEL,
        timeout: float = DEFAULT_TIMEOUT,
        api_key: Optional[str] = None
    ):
        """
        Initialize Async Ollama client
        
        Args:
            base_url: Ollama server URL (e.g., "http://abc123.ngrok.io")
            model: Model name (default: "mistral:7b")
            timeout: Request timeout in seconds
            api_key: Optional API key for authentication
        """
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        self.api_key = api_key
        
        # Ollama API endpoint
        self.generate_endpoint = f"{self.base_url}/api/generate"
        
        # Shared AsyncClient for connection pooling
        # Note: In a real app, this should be closed on shutdown (e.g., via lifespan)
        # For now, we will use it as a persistent object.
        self.client = httpx.AsyncClient(
            timeout=self.timeout,
            headers=self._get_headers()
        )
        
        logger.info(f"Async OllamaLLMClient initialized: {self.base_url}, model: {self.model}")

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def close(self):
        """Close the underlying HTTP client"""
        await self.client.aclose()
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = DEFAULT_TEMPERATURE,
        top_p: float = 0.9,
        stop_sequences: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Generate text using Ollama server (Async)
        
        Returns:
            {
                "text": str,
                "tokens_used": int,
                "latency_ms": int,
                "status": "SUCCESS" | "ERROR",
                "error_type": str | None
            }
        """
        start_time = time.time()
        
        # Build request payload
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,  # Get complete response
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "top_p": top_p,
            }
        }
        
        if stop_sequences:
            payload["options"]["stop"] = stop_sequences
        
        # Log prompt hash (not full text for privacy)
        prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()[:16]
        logger.info(f"Generating with prompt_hash: {prompt_hash}")
        
        try:
            # Make request with retry
            response_data = await self._make_request_with_retry(payload)
            
            if response_data is None:
                return self._error_response("LLM_TIMEOUT", "Request timed out or failed after retries")
            
            # Extract generated text
            generated_text = response_data.get("response", "")
            
            # Calculate metrics
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Ollama returns token counts in eval_count
            tokens_used = response_data.get("eval_count", 0)
            
            # Log response hash
            response_hash = hashlib.sha256(generated_text.encode()).hexdigest()[:16]
            logger.info(f"Generated response_hash: {response_hash}, tokens: {tokens_used}, latency: {latency_ms}ms")
            
            return {
                "text": generated_text,
                "tokens_used": tokens_used,
                "latency_ms": latency_ms,
                "status": "SUCCESS",
                "error_type": None,
                "model": self.model,
                "temperature": temperature
            }
        
        except httpx.TimeoutException:
            logger.error(f"LLM request timeout after {self.timeout}s")
            return self._error_response("LLM_TIMEOUT", f"Request timed out after {self.timeout}s")
        
        except httpx.RequestError as e:
            logger.error(f"LLM connection error: {e}")
            return self._error_response("LLM_OFFLINE", "Ollama server not reachable")
        
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return self._error_response("LLM_ERROR", str(e))
    
    async def _make_request_with_retry(self, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Make Async HTTP request with retry logic and exponential backoff"""
        
        for attempt in range(self.MAX_RETRIES + 1):
            try:
                response = await self.client.post(
                    self.generate_endpoint,
                    json=payload
                )
                
                # Check status code
                if response.status_code == 200:
                    return response.json()
                elif response.status_code >= 500:
                    # Server error - retry
                    if attempt < self.MAX_RETRIES:
                        sleep_time = self.RETRY_BACKOFF_FACTOR * (2 ** attempt)
                        logger.warning(f"Server error {response.status_code}, retrying in {sleep_time}s... (attempt {attempt + 1})")
                        await asyncio.sleep(sleep_time)
                        continue
                    else:
                        logger.error(f"Server error {response.status_code} after retries")
                        return None
                else:
                    # Client error - don't retry
                    logger.error(f"Client error {response.status_code}: {response.text}")
                    return None
            
            except (httpx.TimeoutException, httpx.ConnectError) as e:
                if attempt < self.MAX_RETRIES:
                    sleep_time = self.RETRY_BACKOFF_FACTOR * (2 ** attempt)
                    logger.warning(f"Network error ({type(e).__name__}), retrying in {sleep_time}s... (attempt {attempt + 1})")
                    await asyncio.sleep(sleep_time)
                    continue
                else:
                    raise
        
        return None
    
    def _error_response(self, error_type: str, message: str) -> Dict[str, Any]:
        """Build error response"""
        return {
            "text": "",
            "tokens_used": 0,
            "latency_ms": 0,
            "status": "ERROR",
            "error_type": error_type,
            "error_message": message
        }
    
    async def health_check(self) -> bool:
        """
        Check if Ollama server is reachable (Async)
        
        Returns:
            True if server is healthy, False otherwise
        """
        try:
            # Ollama has a /api/tags endpoint for health check
            health_endpoint = f"{self.base_url}/api/tags"
            response = await self.client.get(health_endpoint, timeout=5.0)
            
            if response.status_code == 200:
                logger.info("Ollama server health check: OK")
                return True
            else:
                logger.warning(f"Ollama server health check failed: {response.status_code}")
                return False
        
        except Exception as e:
            logger.warning(f"Ollama server health check error: {e}")
            return False


# ===========================
# Mock LLM Client (for testing without Colab)
# ===========================

class MockLLMClient:
    """
    Mock LLM client for testing without remote server
    
    Returns template-based responses (Async compatible)
    """
    
    def __init__(self):
        logger.info("MockLLMClient initialized (testing mode)")
    
    async def close(self):
        """No-op for mock"""
        pass

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate mock response based on prompt (Async)
        """
        # Extract craft name from prompt (simple heuristic)
        craft_name = "traditional craft"
        if "Madhubani" in prompt or "MADHUBANI" in prompt:
            craft_name = "Madhubani painting"
        elif "Warli" in prompt or "WARLI" in prompt:
            craft_name = "Warli art"
        elif "Gond" in prompt or "GOND" in prompt:
            craft_name = "Gond art"
        
        # Simulate network delay
        await asyncio.sleep(0.1)

        # Generate simple mock response
        mock_text = f"This is a {craft_name} from India. It represents traditional artistic heritage passed down through generations. The craft uses natural materials and traditional techniques. [SOURCE: MOCK_001]"
        
        return {
            "text": mock_text,
            "tokens_used": len(mock_text.split()),
            "latency_ms": 100,
            "status": "SUCCESS",
            "error_type": None,
            "model": "mock",
            "temperature": temperature
        }
    
    async def health_check(self) -> bool:
        """Mock health check always returns True"""
        return True
