import asyncio
import json
import logging
import os
from typing import Any, Dict

import boto3
from botocore.exceptions import (
    ClientError,
    NoCredentialsError
)

from app.llm_backends.base_backend import LLMBackend

logger = logging.getLogger(__name__)

# Verified model ID from AWS Bedrock console
# 02 Dec 2025 — Nova 2 Lite
# Do NOT confuse with amazon.nova-lite-v1:0
# which is Nova Lite used for visual grounding only
MODEL_ID = "amazon.nova-2-lite-v1:0"


class Nova2Backend(LLMBackend):
    """
    Amazon Nova 2 Lite backend via AWS Bedrock.
    
    Uses run_in_executor for async compatibility
    since boto3 is synchronous.
    
    Fails gracefully if AWS credentials are missing
    — logs warning and marks itself unavailable
    rather than crashing startup.
    
    Model: amazon.nova-2-lite-v1:0
    Role: Content generation (NOT visual grounding)
    Visual grounding uses: amazon.nova-lite-v1:0
    """

    def __init__(self):
        self.model_id = os.getenv(
            "NOVA2_MODEL_ID", MODEL_ID
        )
        self.region = os.getenv(
            "BEDROCK_REGION",
            os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        )
        self._client = None
        self._available = False
        self._init_client()

    def _init_client(self):
        """
        Initialise boto3 bedrock-runtime client.
        Marks backend unavailable if credentials
        are missing rather than raising at startup.
        """
        try:
            self._client = boto3.client(
                "bedrock-runtime",
                region_name=self.region,
                aws_access_key_id=os.getenv(
                    "AWS_ACCESS_KEY_ID"
                ),
                aws_secret_access_key=os.getenv(
                    "AWS_SECRET_ACCESS_KEY"
                ),
                aws_session_token=os.getenv(
                    "AWS_SESSION_TOKEN"
                )
            )
            self._available = True
            logger.info(
                f"[Nova2Backend] Initialised. "
                f"Model: {self.model_id} "
                f"Region: {self.region}"
            )
        except NoCredentialsError:
            logger.warning(
                "[Nova2Backend] AWS credentials not "
                "found. Backend marked unavailable. "
                "Set AWS_ACCESS_KEY_ID and "
                "AWS_SECRET_ACCESS_KEY in .env"
            )
            self._available = False
        except Exception as e:
            logger.warning(
                f"[Nova2Backend] Init failed: {e}. "
                f"Backend marked unavailable."
            )
            self._available = False

    def is_available(self) -> bool:
        # Check that credentials are actually set (not just empty strings)
        has_key = bool(os.getenv("AWS_ACCESS_KEY_ID", "").strip())
        has_secret = bool(os.getenv("AWS_SECRET_ACCESS_KEY", "").strip())
        return self._available and has_key and has_secret

    async def health_check(self) -> bool:
        """
        Fast health check for Nova2Backend.
        Returns True if AWS credentials were valid
        at startup and client was initialised.
        Does NOT make a live Bedrock API call —
        that would be too slow for a health check.
        Must complete in under 2 seconds per 
        base class requirement.
        """
        return self._available and self._client is not None

    def get_backend_name(self) -> str:
        """
        Return backend identifier for logging.
        Required by LLMBackend abstract interface.
        """
        return "nova2"

    def _invoke_sync(
        self,
        prompt: str,
        max_tokens: int,
        temperature: float
    ) -> Dict[str, Any]:
        """
        Synchronous Bedrock invocation.
        Called via run_in_executor to avoid
        blocking the event loop.
        """
        body = json.dumps({
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ],
            "inferenceConfig": {
                "maxTokens": max_tokens,
                "temperature": temperature
            }
        })

        response = self._client.invoke_model(
            modelId=self.model_id,
            body=body,
            contentType="application/json",
            accept="application/json"
        )

        response_body = json.loads(
            response["body"].read()
        )

        # Extract text from Nova 2 response structure
        output_text = ""

        # Primary extraction path for Nova 2
        if "output" in response_body:
            message = response_body["output"].get(
                "message", {}
            )
            content = message.get("content", [])
            for block in content:
                if block.get("type") == "text":
                    output_text += block.get(
                        "text", ""
                    )
                elif "text" in block:
                    output_text += block["text"]

        # Fallback extraction paths
        if not output_text:
            if "content" in response_body:
                for block in response_body["content"]:
                    if isinstance(block, dict):
                        output_text += block.get(
                            "text", ""
                        )
            elif "completion" in response_body:
                output_text = response_body[
                    "completion"
                ]

        if not output_text:
            logger.warning(
                f"[Nova2Backend] Empty response. "
                f"Full body: {response_body}"
            )

        usage = response_body.get("usage", {})

        return {
            "status": "SUCCESS",
            "text": output_text,
            "backend": "nova2",
            "usage": {
                "input_tokens": usage.get(
                    "inputTokens", 0
                ),
                "output_tokens": usage.get(
                    "outputTokens", 0
                )
            }
        }

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Async generate via run_in_executor.

        Raises RuntimeError if backend unavailable
        so LLMRouter falls back to next backend.
        """
        if not self._available:
            raise RuntimeError(
                "Nova2Backend unavailable. "
                "Check AWS credentials and "
                "BEDROCK_REGION in .env"
            )

        if not self._client:
            raise RuntimeError(
                "Nova2Backend client not initialised."
            )

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self._invoke_sync,
                prompt,
                max_tokens,
                temperature
            )

            logger.info(
                f"[Nova2Backend] Generation complete. "
                f"Input tokens: "
                f"{result['usage']['input_tokens']} "
                f"Output tokens: "
                f"{result['usage']['output_tokens']}"
            )

            return result

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            logger.error(
                f"[Nova2Backend] ClientError: "
                f"{error_code} — {e}"
            )
            raise RuntimeError(
                f"Nova2Backend ClientError: "
                f"{error_code}"
            ) from e

        except Exception as e:
            logger.error(
                f"[Nova2Backend] Generation "
                f"failed: {e}"
            )
            raise RuntimeError(
                f"Nova2Backend failed: {e}"
            ) from e
