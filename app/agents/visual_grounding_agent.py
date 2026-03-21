"""
Visual Grounding Agent - Amazon Nova Lite Integration

Performs structured visual grounding on craft images using Amazon Nova Lite.
Outputs ONLY observable visual elements — no cultural inference, no mythology,
no identity guessing. Acts as a hallucination firewall layer.

Model: amazon.nova-lite-v1:0 (AWS Bedrock)
"""

import logging
import json
import base64
import asyncio
import os
from typing import Dict, Any, Optional, Tuple
from pathlib import Path

import boto3
from botocore.exceptions import ClientError, BotoCoreError

from app.agents.base_agent import BaseAgent
from app.agents.schemas import get_current_timestamp

logger = logging.getLogger(__name__)

# --- Constants ---
MODEL_ID = "apac.amazon.nova-lite-v1:0"
BEDROCK_REGION = os.getenv("BEDROCK_REGION", "us-east-1")
TIMEOUT_SECONDS = 20

# Required keys in the grounding output schema
GROUNDING_SCHEMA_KEYS = {
    "artform_visual_style_observed": "",
    "main_subjects": [],
    "visible_characters": [],
    "objects": [],
    "animals": [],
    "symbols": [],
    "architectural_elements": [],
    "color_palette": [],
    "background_description": "",
    "composition_notes": "",
    "visual_density": "medium",
    "confidence_notes": "",
}

# Hallucination firewall prompt — strict visual-only grounding
GROUNDING_PROMPT = """You are a strict visual grounding system. Analyze the provided image and describe ONLY what is visually observable.

CRITICAL RULES:
1. Describe ONLY visible elements in the image.
2. Do NOT infer cultural meaning, mythology, or historical significance.
3. Do NOT guess identities of people, deities, or characters.
4. Do NOT expand into narrative or storytelling.
5. Do NOT make assumptions about what is not clearly visible.
6. If you are uncertain about any element, leave the corresponding field empty or use an empty array.
7. For visual_density, use ONLY one of: "low", "medium", "high".

Return ONLY a valid JSON object with EXACTLY this schema (no markdown, no explanation, no wrapping):

{
  "artform_visual_style_observed": "<describe the visual art style you observe, e.g. painting, textile, carving>",
  "main_subjects": ["<list main visible subjects>"],
  "visible_characters": ["<list any visible human or humanoid figures — describe appearance only, do NOT identify>"],
  "objects": ["<list visible objects>"],
  "animals": ["<list visible animals>"],
  "symbols": ["<list visible symbols or motifs — describe shape/appearance only>"],
  "architectural_elements": ["<list any visible architectural features>"],
  "color_palette": ["<list dominant colors observed>"],
  "background_description": "<describe the background>",
  "composition_notes": "<describe layout, orientation, focal points>",
  "visual_density": "<low | medium | high>",
  "confidence_notes": "<note any areas of uncertainty>"
}

Return ONLY the JSON. No other text."""


class VisualGroundingAgent(BaseAgent):
    """
    Visual Grounding Agent using Amazon Nova Lite.
    
    Performs structured visual analysis of craft images,
    returning only observable visual elements in strict JSON format.
    Acts as a hallucination firewall — no cultural interpretation,
    no mythology inference, no identity guessing.
    
    Inputs:
        - mission_id: str
        - image_path: str (local filesystem path to image)
    
    Outputs:
        - visual_grounding_uri: str (path to saved artifact)
        - grounding_data: dict (parsed visual grounding JSON)
    """
    
    AGENT_NAME = "VisualGroundingAgent"
    AGENT_VERSION = "v1.0"
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Initialize Bedrock client
        try:
            self.bedrock_client = boto3.client(
                "bedrock-runtime",
                region_name=BEDROCK_REGION
            )
            self.logger.info(
                f"{self.AGENT_NAME} initialized with model={MODEL_ID}, "
                f"region={BEDROCK_REGION}"
            )
        except Exception as e:
            self.logger.warning(
                f"{self.AGENT_NAME} Bedrock client init failed: {e}. "
                f"Agent will fail at runtime if called."
            )
            self.bedrock_client = None
    
    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
    
    def validate_inputs(self, inputs: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate required inputs: mission_id and image_path."""
        if not inputs.get("mission_id"):
            return False, "Missing required field: mission_id"
        if not inputs.get("image_path"):
            return False, "Missing required field: image_path"
        
        image_path = Path(inputs["image_path"])
        if not image_path.exists():
            return False, f"Image file not found: {inputs['image_path']}"
        if not image_path.is_file():
            return False, f"Image path is not a file: {inputs['image_path']}"
        
        return True, None
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute visual grounding analysis.
        
        1. Read image as raw bytes
        2. Call Amazon Nova Lite via Bedrock
        3. Parse and validate the JSON response
        4. Save artifact
        5. Return structured output
        """
        mission_id = inputs["mission_id"]
        image_path = Path(inputs["image_path"])
        
        self.logger.info(f"Starting visual grounding for mission {mission_id}")
        
        # DEBUG: Log the image path being used
        self.logger.info(
            f"[Visual Grounding DEBUG] "
            f"Analyzing image at path: {image_path} "
            f"File size: {os.path.getsize(image_path)} "
            f"bytes"
        )
        
        # --- Step 1: Read and encode image ---
        image_base64, media_type = self._read_and_encode_image(image_path)
        
        # --- Step 2: Call Nova Lite ---
        raw_response = await self._call_nova_lite(image_base64, media_type)
        
        # --- Step 3: Parse and validate JSON ---
        grounding_data = self._parse_grounding_response(raw_response)
        
        # --- Step 4: Add metadata ---
        grounding_data["agent_version"] = self.AGENT_VERSION
        grounding_data["created_at"] = get_current_timestamp()
        
        # --- Step 5: Save artifact ---
        artifact_path = self.create_artifact(
            mission_id=mission_id,
            artifact_name="visual_grounding.json",
            data=grounding_data,
            validate=False
        )
        
        self.logger.info(
            f"Visual grounding completed for mission {mission_id}: "
            f"artifact saved to {artifact_path}"
        )
        
        # --- Step 6: Return output ---
        return {
            "visual_grounding_uri": str(artifact_path),
            "grounding_data": grounding_data
        }
    
    def _read_and_encode_image(self, image_path: Path) -> Tuple[bytes, str]:
        """
        Read image from disk and return raw bytes + format string.
        
        Nova Lite expects raw bytes (not base64) and a format
        string like "jpeg" or "png" (not MIME type).
        
        Returns:
            (image_bytes, format_string)
        """
        suffix = image_path.suffix.lower()
        format_map = {
            ".jpg": "jpeg",
            ".jpeg": "jpeg",
            ".png": "png",
            ".webp": "webp",
            ".gif": "gif",
        }
        format_str = format_map.get(suffix, "jpeg")
        
        with open(image_path, "rb") as f:
            image_bytes = f.read()
        
        self.logger.info(
            f"Image loaded: {len(image_bytes)} bytes, format={format_str}"
        )
        
        return image_bytes, format_str
    
    async def _call_nova_lite(self, image_bytes: bytes, image_format: str) -> str:
        """
        Call Amazon Nova Lite via Bedrock invoke_model.
        
        Uses the Nova-native message format (NOT Anthropic format).
        Image is sent as raw bytes with format string.
        Runs the synchronous boto3 call in a thread executor to remain async.
        
        Returns:
            Raw text response from the model.
        """
        if not self.bedrock_client:
            raise RuntimeError(
                "Bedrock client not initialized. Check AWS credentials and region."
            )
        
        # Nova Lite native payload for invoke_model API
        # Key differences from Anthropic/Claude format:
        # - No "type" field on content blocks (Nova infers from keys)
        # - Image uses {"image": {"format": "jpeg", "source": {"bytes": raw_bytes}}}
        # - Text uses {"text": "..."} directly
        # - inferenceConfig uses camelCase "maxTokens" not "max_new_tokens"
        request_body = {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "image": {
                                "format": image_format,
                                "source": {
                                    "bytes": base64.b64encode(image_bytes).decode("utf-8")
                                }
                            }
                        },
                        {
                            "text": GROUNDING_PROMPT
                        }
                    ]
                }
            ],
            "inferenceConfig": {
                "maxTokens": 512,
                "temperature": 0.1
            }
        }
        
        self.logger.info(f"Calling Nova Lite model: {MODEL_ID}")
        
        # DEBUG: Log image info (we don't have access to original path here, but can log bytes size)
        self.logger.info(
            f"[Visual Grounding DEBUG] "
            f"Processing image bytes: {len(image_bytes)} bytes"
        )
        
        # Run synchronous boto3 call in executor to avoid blocking
        loop = asyncio.get_event_loop()
        
        try:
            response = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    lambda: self.bedrock_client.invoke_model(
                        modelId=MODEL_ID,
                        body=json.dumps(request_body),
                        contentType="application/json",
                        accept="application/json"
                    )
                ),
                timeout=20
            )
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Nova Lite call timed out after 20s"
            )
        except (ClientError, BotoCoreError) as e:
            raise RuntimeError(f"Bedrock API error: {e}")
        
        # Extract text from Nova invoke_model response
        # Nova response structure: {"output": {"message": {"content": [{"text": "..."}]}}}
        # Fallback: {"content": [{"text": "..."}]}
        try:
            response_body = json.loads(response["body"].read().decode("utf-8"))
            
            result_text = ""
            
            # Primary extraction path (Nova 2 / Nova Lite format)
            if "output" in response_body:
                message = response_body["output"].get("message", {})
                content = message.get("content", [])
                for block in content:
                    if "text" in block:
                        result_text += block["text"]
            
            # Fallback extraction path
            if not result_text and "content" in response_body:
                for block in response_body["content"]:
                    if isinstance(block, dict) and "text" in block:
                        result_text += block["text"]
            
            if not result_text:
                self.logger.warning(
                    f"Nova Lite returned empty/unexpected response structure. "
                    f"Keys: {list(response_body.keys())}"
                )
                raise ValueError("Nova Lite returned empty response")
            
            self.logger.info(
                f"Nova Lite response received: {len(result_text)} chars"
            )
            return result_text
            
        except (KeyError, IndexError) as e:
            raise ValueError(f"Unexpected Nova Lite response structure: {e}")
    
    def _parse_grounding_response(self, raw_response: str) -> Dict[str, Any]:
        """
        Parse the raw model response into validated grounding JSON.
        
        - Attempts JSON parsing
        - Falls back to extracting JSON from markdown code blocks
        - Validates all required keys exist
        - Fills missing keys with defaults
        """
        grounding_data = None
        
        # Attempt 1: Direct JSON parse
        try:
            grounding_data = json.loads(raw_response.strip())
        except json.JSONDecodeError:
            pass
        
        # Attempt 2: Extract from markdown code block
        if grounding_data is None:
            try:
                # Try to find JSON between ```json ... ``` or ``` ... ```
                text = raw_response.strip()
                if "```json" in text:
                    json_str = text.split("```json")[1].split("```")[0].strip()
                    grounding_data = json.loads(json_str)
                elif "```" in text:
                    json_str = text.split("```")[1].split("```")[0].strip()
                    grounding_data = json.loads(json_str)
            except (json.JSONDecodeError, IndexError):
                pass
        
        # Attempt 3: Try to find first { ... } block
        if grounding_data is None:
            try:
                text = raw_response.strip()
                start = text.index("{")
                end = text.rindex("}") + 1
                json_str = text[start:end]
                grounding_data = json.loads(json_str)
            except (ValueError, json.JSONDecodeError):
                pass
        
        # Final fallback: empty schema
        if grounding_data is None:
            self.logger.warning(
                "Failed to parse Nova Lite response as JSON. "
                "Using empty grounding schema."
            )
            grounding_data = {}
        
        # Validate and fill missing keys with defaults
        validated = {}
        for key, default_value in GROUNDING_SCHEMA_KEYS.items():
            value = grounding_data.get(key, default_value)
            
            # Type enforcement
            if isinstance(default_value, list) and not isinstance(value, list):
                value = [value] if value else []
            elif isinstance(default_value, str) and not isinstance(value, str):
                value = str(value) if value else default_value
            
            validated[key] = value
        
        # Enforce visual_density enum
        if validated["visual_density"] not in ("low", "medium", "high"):
            validated["visual_density"] = "medium"
        
        return validated
