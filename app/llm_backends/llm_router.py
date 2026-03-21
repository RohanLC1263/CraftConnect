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

from .nova2_backend import Nova2Backend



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

        nova2 = Nova2Backend()



        self.backends = {

            "nova2": nova2,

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

    

    async def get_backend(self) -> Tuple[LLMBackend, str, Optional[str]]:

        """

        Get first available backend from fallback chain (Async).

        

        Returns:

            (backend, backend_name, fallback_reason)

            

        CRITICAL: Always returns a backend (Mock as last resort)

        """

        # Build fallback chain dynamically

        # Nova2 is primary only if AWS credentials present

        fallback_order = []



        if self.backends["nova2"].is_available():

            fallback_order.append("nova2")

            logger.info(

                "[LLMRouter] Nova2 available. "

                "Using as primary backend."

            )

        else:

            logger.warning(

                "[LLMRouter] Nova2 unavailable. "

                "Falling back to Groq as primary."

            )



        fallback_order.extend([

            "groq",

            "gemini",

            "ollama",

            "mock"

        ])



        logger.info(

            f"[LLMRouter] Fallback chain: "

            f"{fallback_order}"

        )



        # Try each backend in order

        for backend_name in fallback_order:

            if not self._is_in_cooldown(backend_name) and await self.backends[backend_name].health_check():

                logger.info(f"Using {backend_name} backend")

                return self.backends[backend_name], backend_name, None

            else:

                logger.warning(f"{backend_name} unavailable or in cooldown, trying next...")

        

        # Mock (Last Resort - Always succeeds)

        logger.warning("Using Mock backend (TEST ONLY - all real LLM backends unavailable)")

        return self.backends["mock"], "mock", "all_llms_unavailable"

    

    async def generate_with_fallback(

        self,

        prompt: str,

        max_tokens: int = 500,

        temperature: float = 0.3

    ) -> Tuple[dict, str, Optional[str]]:

        """

        Generate text with automatic fallback on errors (Async).

        

        Returns:

            (llm_response, backend_used, fallback_reason)

            

        CRITICAL: Always succeeds (Mock backend as last resort)

        """

        # Get initial backend

        backend, backend_name, initial_fallback_reason = await self.get_backend()

        

        # Try generation — wrap in try/except because some backends (e.g. Nova2)

        # raise RuntimeError instead of returning {status: ERROR}

        try:

            response = await backend.generate(prompt, max_tokens, temperature)

        except Exception as e:

            logger.warning(f"{backend_name} raised exception during generate: {e}")

            response = {"status": "ERROR", "error_type": type(e).__name__, "text": ""}

        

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

            

            # Set cooldown for failed backend

            self._set_cooldown(backend_name)

            

            # Build remaining fallback chain (skip the backend that just failed)

            full_chain = ["nova2", "groq", "gemini", "ollama", "mock"]

            try:

                failed_idx = full_chain.index(backend_name)

                remaining = full_chain[failed_idx + 1:]

            except ValueError:

                remaining = ["groq", "gemini", "ollama", "mock"]

            

            logger.info(f"[LLMRouter] Trying remaining fallback chain: {remaining}")

            

            for next_backend_name in remaining:

                if next_backend_name == "mock":

                    # Mock is always the last resort

                    break

                if self._is_in_cooldown(next_backend_name):

                    logger.warning(f"{next_backend_name} in cooldown, skipping...")

                    continue

                try:

                    if not await self.backends[next_backend_name].health_check():

                        logger.warning(f"{next_backend_name} health check failed, skipping...")

                        continue

                    logger.info(f"Attempting {next_backend_name} fallback...")

                    response = await self.backends[next_backend_name].generate(prompt, max_tokens, temperature)

                    if response["status"] == "SUCCESS":

                        logger.info(f"✓ {next_backend_name} fallback successful!")

                        return response, next_backend_name, fallback_reason

                    else:

                        logger.warning(f"{next_backend_name} also failed: {response.get('error_type')}")

                        self._set_cooldown(next_backend_name)

                except Exception as e:

                    logger.warning(f"{next_backend_name} raised exception: {e}")

                    self._set_cooldown(next_backend_name)

            

            # Last resort: Mock

            logger.warning("All real LLMs failed, using Mock backend (TEST ONLY)...")

            response = await self.backends["mock"].generate(prompt, max_tokens, temperature)

            return response, "mock", "all_llms_failed"

        

        # Success on first try

        return response, backend_name, initial_fallback_reason

    async def generate_for_translation(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.1
    ) -> Tuple[dict, str, Optional[str]]:
        """
        Generate text for translation tasks only.
        
        Uses a restricted fallback chain: Groq → Gemini only.
        Never falls back to Ollama or Mock — translation quality 
        must be consistent and Mock produces unusable output.
        
        Returns:
            (llm_response, backend_used, fallback_reason)
        """
        translation_chain = ["groq", "gemini"]
        
        logger.info("[LLMRouter] Translation request — using restricted chain: groq → gemini")
        
        for backend_name in translation_chain:
            if self._is_in_cooldown(backend_name):
                logger.warning(f"[LLMRouter] {backend_name} in cooldown, skipping for translation...")
                continue
            try:
                if not await self.backends[backend_name].health_check():
                    logger.warning(f"[LLMRouter] {backend_name} health check failed, skipping...")
                    continue
                response = await self.backends[backend_name].generate(prompt, max_tokens, temperature)
                if response["status"] == "SUCCESS":
                    logger.info(f"[LLMRouter] Translation successful via {backend_name}")
                    return response, backend_name, None
                else:
                    logger.warning(f"[LLMRouter] {backend_name} failed for translation: {response.get('error_type')}")
                    self._set_cooldown(backend_name)
            except Exception as e:
                logger.warning(f"[LLMRouter] {backend_name} raised exception during translation: {e}")
                self._set_cooldown(backend_name)
        
        # All translation backends failed — return error, do not fall back to Mock
        logger.error("[LLMRouter] All translation backends failed. Returning error.")
        return {
            "status": "ERROR",
            "error_type": "TRANSLATION_BACKENDS_UNAVAILABLE",
            "text": ""
        }, "none", "all_translation_backends_failed"
