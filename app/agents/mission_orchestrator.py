"""
Mission Orchestrator Agent - Phase 7 (Hardened)

Coordinates the end-to-end pipeline:
Image -> Classification -> RAG Retrieval -> Story Generation -> Mission Report

Responsibilities:
1. Orchestrate data flow between agents
2. Handle failures and fallbacks at each stage
3. Aggregate results into MissionReport
4. Maintain audit trail of the execution
5. Enforce safety, timeouts, and validation

This agent is the primary entry point for the "Analyze Craft" feature.
"""

import logging
import json
import os
import shutil
import time
from typing import Dict, Any, Optional, List, Callable, Tuple
from pathlib import Path
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor, TimeoutError

from app.agents.base_agent import BaseAgent
from app.agents.schemas import get_current_timestamp
from app.agents.mission_report_schema import MissionReport, MissionAuditTrail
from app.utils.image_validation import validate_image
from app.utils.error_types import MissionStatus, ErrorCode, get_error_details
from app.agents.schemas import AgentStatus

# Agent Imports
from craft_classifier_agent.agent import CraftClassifierAgent
from craft_classifier_agent.contract import AgentInput as ClassifierInput
from app.agents.rag_retriever_agent import RAGRetrieverAgent
from app.agents.story_generation_agent import StoryGenerationAgent
from app.agents.image_quality_agent import ImageQualityAgent
from app.agents.artisan_trust_profile_agent import ArtisanTrustProfileAgent
from app.agents.listing_content_assistant import ListingContentAssistant
from app.agents.marketplace_readiness_agent import MarketplaceReadinessAgent
from app.schemas.marketplace_readiness import MarketplaceReadinessInput, ImageMetadata
from app.agents.llm_client import MockLLMClient
from PIL import Image

logger = logging.getLogger(__name__)

# Timeout Constants (Seconds) - Configurable via env vars with validation
try:
    TIMEOUT_CLASSIFICATION = int(os.getenv("TIMEOUT_CLASSIFICATION", "60"))
    TIMEOUT_RAG = int(os.getenv("TIMEOUT_RAG", "30"))
    TIMEOUT_STORY = int(os.getenv("TIMEOUT_STORY", "120"))
except ValueError as e:
    logger.warning(f"Invalid timeout env var, using defaults: {e}")
    TIMEOUT_CLASSIFICATION = 60
    TIMEOUT_RAG = 30
    TIMEOUT_STORY = 120

# Data directory - Configurable via env var
DATA_DIR = os.getenv("CRAFTCONNECT_DATA_DIR", "data")

class MissionOrchestratorAgent(BaseAgent):
    AGENT_NAME = "MissionOrchestratorAgent"
    AGENT_VERSION = "v1.1" # Bumped for hardening
    
    def __init__(
        self, 
        classifier_agent=None, 
        rag_agent=None, 
        story_agent=None,
        marketplace_agent=None, 
        llm_base_url: Optional[str] = None, 
        use_mock_llm: bool = False, 
        **kwargs
    ):
        super().__init__(**kwargs)
        
        # Initialize Sub-Agents
        self.logger.info("Initializing Sub-Agents...")
        
        # Craft Classifier
        if classifier_agent:
            self.classifier_agent = classifier_agent
            self.logger.info("CraftClassifierAgent: Injected")
        else:
            try:
                self.classifier_agent = CraftClassifierAgent()
                self.logger.info("CraftClassifierAgent: READY")
            except Exception as e:
                self.logger.error(f"CraftClassifierAgent Init Failed: {e}")
                self.classifier_agent = None
            
        # RAG Retriever
        if rag_agent:
            self.rag_agent = rag_agent
            self.logger.info("RAGRetrieverAgent: Injected")
        else:
            try:
                self.rag_agent = RAGRetrieverAgent()
                self.logger.info("RAGRetrieverAgent: READY")
            except Exception as e:
                self.logger.error(f"RAGRetrieverAgent Init Failed: {e}")
                self.rag_agent = None
            
        # Story Generation
        if story_agent:
            self.story_agent = story_agent
            self.logger.info("StoryGenerationAgent: Injected")
        else:
            try:
                self.story_agent = StoryGenerationAgent(
                    llm_base_url=llm_base_url,
                    use_mock_llm=use_mock_llm
                )
                self.logger.info("StoryGenerationAgent: READY")
            except Exception as e:
                self.logger.error(f"StoryGenerationAgent Init Failed: {e}")
                self.story_agent = None

        # Image Quality Agent
        try:
            self.image_quality_agent = ImageQualityAgent(logger=self.logger)
            self.logger.info("ImageQualityAgent: READY")
        except Exception as e:
            self.logger.error(f"ImageQualityAgent Init Failed: {e}")
            self.image_quality_agent = None

        # Artisan Trust Profile Agent
        try:
            self.artisan_trust_agent = ArtisanTrustProfileAgent(logger=self.logger)
            self.logger.info("ArtisanTrustProfileAgent: READY")
        except Exception as e:
            self.logger.error(f"ArtisanTrustProfileAgent Init Failed: {e}")
            self.artisan_trust_agent = None

        # Listing Content Assistant
        try:
            self.listing_assistant = ListingContentAssistant(logger=self.logger)
            self.logger.info("ListingContentAssistant: READY")
        except Exception as e:
            self.logger.error(f"ListingContentAssistant Init Failed: {e}")
            self.listing_assistant = None

        # Marketplace Readiness
        if marketplace_agent:
            self.marketplace_agent = marketplace_agent
            self.logger.info("MarketplaceReadinessAgent: Injected")
        else:
            try:
                self.marketplace_agent = MarketplaceReadinessAgent(logger=self.logger)
                self.logger.info("MarketplaceReadinessAgent: READY")
            except Exception as e:
                self.logger.error(f"MarketplaceReadinessAgent Init Failed: {e}")
                self.marketplace_agent = None

        # Packager (Platform Exports)
        try:
            from app.agents.packager_agent import PackagerAgent
            self.packager_agent = PackagerAgent()
            self.logger.info("PackagerAgent: READY")
        except Exception as e:
            self.logger.error(f"PackagerAgent Init Failed: {e}")
            self.packager_agent = None

        # Market Intelligence Agent (Experimental)
        try:
            from app.agents.market_agent import MarketIntelligenceAgent
            self.market_agent = MarketIntelligenceAgent()
            self.logger.info("MarketIntelligenceAgent: READY")
        except Exception as e:
            self.logger.error(f"MarketIntelligenceAgent Init Failed: {e}")
            self.market_agent = None

        # Auth Validator Agent
        try:
            from app.agents.auth_validator_agent import AuthValidatorAgent
            self.auth_validator_agent = AuthValidatorAgent()
            self.logger.info("AuthValidatorAgent: READY")
        except Exception as e:
            self.logger.error(f"AuthValidatorAgent Init Failed: {e}")
            self.auth_validator_agent = None

        # Media agent is optional; keep attribute defined to avoid AttributeError
        self.media_agent = None

        self.executor = ThreadPoolExecutor(max_workers=1)
        self.logger.info(f"{self.AGENT_NAME} Initialized")

    # ... (skipping create_artifact, get_agent_name, get_agent_version, validate_inputs, execute) ...



    # [REMOVED DUPLICATE run_mission STUB]
    # Real implementation acts as the Single Source of Truth below.
    
    def create_artifact(self, mission_id: str, artifact_name: str, data: Dict[str, Any], validate: bool = True) -> Path:
        """
        Override to force artifacts/ subdirectory for all agents.
        Fixes artifact path mismatch issue.
        """
        artifacts_dir = Path(f"{DATA_DIR}/missions/{mission_id}/artifacts")
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        
        artifact_path = artifacts_dir / artifact_name
        with open(artifact_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        
        self.logger.info(f"Saved artifact: {artifact_path}")
        return artifact_path

    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
        
    def validate_inputs(self, inputs: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate inputs - basic checks only"""
        is_valid, error_msg = super().validate_inputs(inputs)
        if not is_valid:
            return is_valid, error_msg
            
        image_path = inputs.get("image_path")
        if not image_path:
             return False, "Missing required field: image_path"
             
        # Basic existence check only (detailed validation in run_mission)
        if not Path(image_path).exists():
            return False, f"Image file not found: {image_path}"
            
        return True, None
        
    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Wrapper for run_mission to satisfy BaseAgent contract"""
        mission_id = inputs.get("mission_id")
        image_path = inputs.get("image_path")
        user_hints = inputs.get("user_hints")
        
        if not mission_id or not image_path:
            raise ValueError("Mission ID and Image Path are required for execution")
            
        report = self.run_mission(mission_id, image_path, user_hints)
        return report.model_dump()

    def run_mission(self, mission_id: str, image_path: str, user_hints: Dict[str, Any] = None) -> MissionReport:
        """
        Execute the full analysis mission for an image with error handling and timeouts.
        Includes packaging and media generation.
        """
        start_time = get_current_timestamp()
        image_id = str(uuid4()) # ID is needed even if validation fails
        
        audit_steps = []  # Will store (timestamp, step_name) tuples
        audit_errors = []
        created_artifacts = [] # Track for cleanup on failure
        
        # State Tracking
        status = MissionStatus.SUCCESS
        error_info = None 
        fallbacks_triggered = False
        fallback_reasons = []
        # Outputs
        classifier_output = None
        rag_output_uri = None
        story_output = None
        story_output_uri = None # Added for Packager scope
        
        # Define demo_mode early to avoid UnboundLocalError
        demo_mode = False
        # StoryGenerationAgent uses LLMRouter; demo_mode is retained only for backward compatibility.
        # Keep it False unless we explicitly detect a mock-only router (not currently exposed).
        
        self.logger.info(f"Starting Mission: {mission_id} for image: {image_path}")
        
        try:
            # --- Step 0: Validation ---
            is_valid, err_code, err_msg = validate_image(image_path)
            if not is_valid:
                raise self._make_structured_error(err_code, err_msg)
            
            # --- Step 0.5: Save Input Image to Artifacts ---
            audit_steps.append((get_current_timestamp(), "Saving Input Image"))
            artifacts_dir = Path(f"{DATA_DIR}/missions/{mission_id}/artifacts")
            artifacts_dir.mkdir(parents=True, exist_ok=True)
            
            input_image_artifact = artifacts_dir / "input_image.jpg"
            shutil.copy2(image_path, input_image_artifact)
            if not input_image_artifact.exists():
                raise RuntimeError(f"Failed to save input image to {input_image_artifact}")
            created_artifacts.append(str(input_image_artifact))
            self.logger.info(f"Saved input image to: {input_image_artifact}")
            
            # --- Step 1: Classification ---
            audit_steps.append((get_current_timestamp(), "Classification Started"))

            if self.classifier_agent is None:
                raise self._make_structured_error(ErrorCode.CLASSIFICATION_FAILED, "CraftClassifierAgent unavailable")
            
            try:
                # Prepare Input
                with open(image_path, "rb") as f:
                    image_data = f.read()
                    
                c_input = ClassifierInput(
                    image_id=uuid4(), 
                    image_data=image_data,
                    user_hints=user_hints or {}
                )
                
                # Execute with Timeout
                classifier_output = self._run_with_timeout(
                    self.classifier_agent.classify, 
                    args=(c_input,),
                    timeout=TIMEOUT_CLASSIFICATION,
                    error_code=ErrorCode.CLASSIFICATION_FAILED
                )
            except Exception as e:
                self.logger.error(f"Classification Failed: {e}")
                audit_errors.append(f"Classification failed: {type(e).__name__}: {e}")
                raise self._make_structured_error(ErrorCode.CLASSIFICATION_FAILED, str(e))
            
            audit_steps.append((get_current_timestamp(), "Classification Completed"))
            self.logger.info(f"Classified as: {classifier_output.predicted_class} ({classifier_output.confidence_score:.2f})")
            
            # Save Classification Artifact to vision/vision_output.json (Studio contract)
            vision_dir = Path(f"{DATA_DIR}/missions/{mission_id}/vision")
            vision_dir.mkdir(parents=True, exist_ok=True)
            
            classification_artifact_data = {
                "predicted_class": classifier_output.predicted_class.value if hasattr(classifier_output.predicted_class, 'value') else str(classifier_output.predicted_class),
                "confidence_score": classifier_output.confidence_score,
                "decision_type": classifier_output.decision_type.value if hasattr(classifier_output.decision_type, 'value') else str(classifier_output.decision_type),
                "decision_reason": classifier_output.decision_reason,
                "top_k_alternatives": classifier_output.top_k_alternatives,
                "created_at": get_current_timestamp(),
                "agent_version": "v1.0"
            }
            vision_output_path = vision_dir / "vision_output.json"
            with open(vision_output_path, "w", encoding="utf-8") as f:
                json.dump(classification_artifact_data, f, indent=2)
            created_artifacts.append(str(vision_output_path))
            self.logger.info(f"Saved vision output to: {vision_output_path}")

            # --- Step 1.5: Image Quality Analysis ---
            # REQUIRED for Chapter 2: VisualInspection
            if self.image_quality_agent:
                try:
                    audit_steps.append((get_current_timestamp(), "Image Quality Analysis Started"))
                    
                    quality_report = self.image_quality_agent.analyze(
                        image_paths=[str(input_image_artifact)],
                        craft_identity=str(classifier_output.predicted_class),
                        marketplace_targets=["amazon", "flipkart"]
                    )
                    
                    # Save to vision/quality_report.json (Studio contract)
                    quality_report_path = vision_dir / "quality_report.json"
                    with open(quality_report_path, "w", encoding="utf-8") as f:
                        json.dump(quality_report.model_dump(), f, indent=2)
                    created_artifacts.append(str(quality_report_path))
                    self.logger.info(f"Saved quality report to: {quality_report_path}")
                    
                    audit_steps.append((get_current_timestamp(), "Image Quality Analysis Completed"))
                except Exception as e:
                    self.logger.error(f"Image Quality Analysis Failed: {e}")
                    audit_errors.append(f"ImageQualityAgent: {e}")
                    # Non-blocking - continue pipeline
            
            
            # --- Step 2: RAG Retrieval ---
            audit_steps.append((get_current_timestamp(), "RAG Retrieval Started"))

            if self.rag_agent is None:
                raise self._make_structured_error(ErrorCode.RAG_FAILED, "RAGRetrieverAgent unavailable")
            
            cc_output_dict = {
                "predicted_class": classifier_output.predicted_class.value,
                "confidence_score": classifier_output.confidence_score,
                "top_k_alternatives": classifier_output.top_k_alternatives,
                "decision_type": classifier_output.decision_type.value,
                "decision_reason": classifier_output.decision_reason
            }
            
            rag_inputs = {
                "mission_id": mission_id,
                "image_id": image_id,
                "craft_classifier_output": cc_output_dict,
                "k": 5
            }
            
            # Execute with Timeout
            rag_result = self._run_with_timeout(
                self.rag_agent.run,
                args=(rag_inputs,),
                timeout=TIMEOUT_RAG,
                error_code=ErrorCode.RAG_FAILED
            )

            # BaseAgent.run() returns wrapper: {status, output, ...}
            if isinstance(rag_result, dict):
                _s = rag_result.get("status")
                if hasattr(_s, "value"):
                    _s = _s.value
                if _s != AgentStatus.SUCCESS.value:
                    raise self._make_structured_error(
                        ErrorCode.RAG_FAILED,
                        rag_result.get("error_message", "RAG retrieval failed")
                    )
            rag_output = rag_result.get("output", rag_result) if isinstance(rag_result, dict) else rag_result

            rag_output_uri = rag_output.get("rag_retrieval_uri") if isinstance(rag_output, dict) else None
            if rag_output_uri:
                created_artifacts.append(rag_output_uri)
                # Artifact now saved directly to artifacts/ by overridden create_artifact()
                self.logger.info(f"RAG artifact saved: {rag_output_uri}")
                
            # Soft Failure check
            if isinstance(rag_output, dict) and rag_output.get("no_matches", False):
                fallbacks_triggered = True
                fallback_reasons.append("RAG: No matches found")
                status = MissionStatus.PARTIAL
                self.logger.warning("RAG Retrieval found no matches.")
            
            audit_steps.append((get_current_timestamp(), "RAG Retrieval Completed"))
            
            # --- Step 3: Story Generation ---
            audit_steps.append((get_current_timestamp(), "Story Gen Started"))

            if self.story_agent is None:
                raise self._make_structured_error(ErrorCode.STORY_GEN_FAILED, "StoryGenerationAgent unavailable")
            
            # Only proceed if we have RAG results or if we accept fallback
            # Currently strict: Need RAG uri. If no matches, agent might still return uri but with empty retrievals.
            if rag_output_uri:
                story_inputs = {
                    "mission_id": mission_id,
                    "image_id": image_id,
                    "rag_retrieval_uri": rag_output_uri,
                    "output_length": "long",
                    "tone": "informative"
                }
                
                try:
                    story_result = self._run_with_timeout(
                        self.story_agent.run,
                        args=(story_inputs,),
                        timeout=TIMEOUT_STORY,
                        error_code=ErrorCode.STORY_GEN_FAILED
                    )

                    if isinstance(story_result, dict):
                        _s = story_result.get("status")
                        if hasattr(_s, "value"):
                            _s = _s.value
                        if _s != AgentStatus.SUCCESS.value:
                            raise self._make_structured_error(
                                ErrorCode.STORY_GEN_FAILED,
                                story_result.get("error_message", "Story generation failed")
                            )
                    story_output_meta = story_result.get("output", story_result) if isinstance(story_result, dict) else story_result

                    story_output_uri = story_output_meta.get("story_output_uri") if isinstance(story_output_meta, dict) else None
                    if story_output_uri:
                        created_artifacts.append(story_output_uri)
                        # Artifact now saved directly to artifacts/ by overridden create_artifact()
                        self.logger.info(f"Story artifact saved: {story_output_uri}")
                        
                        # Load content for report
                        with open(story_output_uri, "r", encoding="utf-8") as f:
                            story_output = json.load(f)
                            
                        if story_output.get("status") != "SUCCESS":
                            fallbacks_triggered = True
                            fallback_reasons.append(f"Story Gen Status: {story_output.get('status')}")
                            status = MissionStatus.PARTIAL
                            
                    audit_steps.append((get_current_timestamp(), "Story Gen Completed"))
                    
                except Exception as e:
                    # If Story Gen fails, we don't abort the whole mission, but degrade to PARTIAL
                    # providing we have classification info.
                    self.logger.error(f"Story Generation Failed: {e}")
                    audit_errors.append(str(e))
                    fallbacks_triggered = True
                    fallback_reasons.append(f"Story Gen Failed: {str(e)}")

            # --- Step 3.5: Artisan Trust Profile Generation ---
            # REQUIRED for Chapter 3: MakersMark
            if self.artisan_trust_agent:
                try:
                    audit_steps.append((get_current_timestamp(), "Artisan Trust Profile Started"))
                    
                    # Generate trust profile based on craft classification
                    craft_identity = str(classifier_output.predicted_class)
                    artisan_inputs = {}  # Empty for now - will be populated by user in Chapter 3
                    
                    trust_profile = self.artisan_trust_agent.analyze(
                        craft_identity=craft_identity,
                        artisan_inputs=artisan_inputs
                    )
                    
                    # Save to artisan/profile.json (Studio contract)
                    artisan_dir = Path(f"{DATA_DIR}/missions/{mission_id}/artisan")
                    artisan_dir.mkdir(parents=True, exist_ok=True)
                    
                    artisan_profile_path = artisan_dir / "profile.json"
                    with open(artisan_profile_path, "w", encoding="utf-8") as f:
                        json.dump(trust_profile.model_dump(), f, indent=2)
                    created_artifacts.append(str(artisan_profile_path))
                    self.logger.info(f"Saved artisan profile to: {artisan_profile_path}")
                    
                    audit_steps.append((get_current_timestamp(), "Artisan Trust Profile Completed"))
                except Exception as e:
                    self.logger.error(f"Artisan Trust Profile Failed: {e}")
                    audit_errors.append(f"ArtisanTrustProfileAgent: {e}")
                    # Non-blocking - continue pipeline
            
            # --- Step 3.7: Listing Content Draft Generation ---
            # REQUIRED for Chapter 4: WorkingDraft
            if self.listing_assistant and story_output:
                try:
                    audit_steps.append((get_current_timestamp(), "Listing Content Draft Started"))
                    
                    # Generate listing draft from validated story
                    craft_identity = str(classifier_output.predicted_class)
                    validated_story = story_output.get("story_text", "")
                    
                    # Create minimal readiness report for listing assistant
                    from app.schemas.marketplace_readiness import MarketplaceReadinessReport, ReadinessChecklistItem
                    minimal_readiness = MarketplaceReadinessReport(
                        eligibility_summary={"status": "eligible", "reasoning": []},
                        readiness_level="READY",
                        readiness_description="Preliminary assessment",
                        checklist=[],
                        suggested_next_steps=[],
                        positive_signals=[],
                        metadata_mapping={},
                        decision_trace={},
                        assumptions_and_limits=[],
                        agent_version="1.0.0"
                    )
                    
                    listing_draft = self.listing_assistant.generate_draft(
                        craft_identity=craft_identity,
                        validated_story=validated_story,
                        readiness_report=minimal_readiness
                    )
                    
                    # Save to listing/draft.json (Studio contract)
                    listing_dir = Path(f"{DATA_DIR}/missions/{mission_id}/listing")
                    listing_dir.mkdir(parents=True, exist_ok=True)
                    
                    listing_draft_path = listing_dir / "draft.json"
                    with open(listing_draft_path, "w", encoding="utf-8") as f:
                        json.dump(listing_draft.model_dump(), f, indent=2)
                    created_artifacts.append(str(listing_draft_path))
                    self.logger.info(f"Saved listing draft to: {listing_draft_path}")
                    
                    audit_steps.append((get_current_timestamp(), "Listing Content Draft Completed"))
                except Exception as e:
                    self.logger.error(f"Listing Content Draft Failed: {e}")
                    audit_errors.append(f"ListingContentAssistant: {e}")
                    # Non-blocking - continue pipeline
            

            # --- Step 4: Marketplace Readiness Analysis ---
            marketplace_report_dict = None
            if self.marketplace_agent and (status == MissionStatus.SUCCESS or status == MissionStatus.PARTIAL):
                try:
                    # Extract Image Metadata (Basic)
                    img_width, img_height = 0, 0
                    try:
                        with Image.open(image_path) as img:
                            img_width, img_height = img.size
                    except Exception:
                        self.logger.warning("Could not extract image dims for readiness Check")

                    # Prepare Input
                    # rag_output_data comes from rag_result dump inside if rag_result block?
                    # We need structured retrievals. 
                    # rag_retrieval_uri points to file. We can reload it or pass raw rag_result if available.
                    # RAGRetriever returns RAGRetrieval object (pydantic). 
                    
                    current_retrievals = []
                    if rag_result and hasattr(rag_result, "retrievals"):
                        # Convert Pydantic retrievals to dicts for safety
                        current_retrievals = [r.model_dump() for r in rag_result.retrievals]
                    
                    mr_input = MarketplaceReadinessInput(
                        craft_identity=classifier_output.predicted_class.value if hasattr(classifier_output.predicted_class, 'value') else str(classifier_output.predicted_class),
                        confidence_score=classifier_output.confidence_score,
                        validated_story=story_output.get("story_text", "") if story_output else "",
                        citations_used=[c.get("source_id") for c in story_output.get("citations", [])] if story_output and story_output.get("citations") else [],
                        retrievals=current_retrievals,
                        image_metadata=ImageMetadata(
                            count=1, # Single image upload for now
                            resolutions=[(img_width, img_height)],
                            average_aspect_ratio=img_width/img_height if img_height else 0.0
                        )
                    )
                    
                    mr_report = self.marketplace_agent.run(mr_input)
                    marketplace_report_dict = mr_report.model_dump()
                    
                    # Save to readiness/report.json (Studio contract)
                    readiness_dir = Path(f"{DATA_DIR}/missions/{mission_id}/readiness")
                    readiness_dir.mkdir(parents=True, exist_ok=True)
                    
                    readiness_report_path = readiness_dir / "report.json"
                    with open(readiness_report_path, "w", encoding="utf-8") as f:
                        json.dump(marketplace_report_dict, f, indent=2)
                    created_artifacts.append(str(readiness_report_path))
                    self.logger.info(f"Saved readiness report to: {readiness_report_path}")
                    
                    audit_steps.append((get_current_timestamp(), "Marketplace Readiness Completed"))
                    
                except Exception as e:
                    self.logger.error(f"Marketplace Analysis Failed: {e}")
                    audit_errors.append(f"MarketplaceAgent: {e}")
                    status = MissionStatus.PARTIAL 
            else:
                audit_steps.append((get_current_timestamp(), "Story Gen Skipped (RAG URI missing)"))
                fallbacks_triggered = True
                fallback_reasons.append("Story Gen Skipped: No RAG data")
                status = MissionStatus.PARTIAL

            # --- Step 5: Market Intelligence (Experimental) ---
            market_snapshot_uri = None
            if self.market_agent and story_output_uri:
                try:
                    audit_steps.append((get_current_timestamp(), "Market Intelligence Started"))
                    
                    market_inputs = {
                        "mission_id": mission_id,
                        "image_id": image_id,
                        "vision_output_uri": str(vision_output_path),
                        "quality_estimate": "intermediate"  # Default for now
                    }
                    market_result = self.market_agent.run(market_inputs)
                    market_inner = market_result.get("output", market_result) if isinstance(market_result, dict) else market_result
                    market_snapshot_uri = market_inner.get("market_snapshot_uri") if isinstance(market_inner, dict) else None
                    
                    if market_snapshot_uri:
                        created_artifacts.append(market_snapshot_uri)
                        # Copy to expected location for frontend (market/pricing_recommendation.json)
                        market_dir = Path(f"{DATA_DIR}/missions/{mission_id}/market")
                        market_dir.mkdir(parents=True, exist_ok=True)
                        import shutil as shu
                        shu.copy2(market_snapshot_uri, market_dir / "pricing_recommendation.json")
                        self.logger.info(f"Saved market snapshot to: {market_snapshot_uri}")
                    
                    audit_steps.append((get_current_timestamp(), "Market Intelligence Completed"))
                except Exception as e:
                    self.logger.error(f"Market Intelligence Failed: {e}")
                    audit_errors.append(f"MarketAgent: {e}")
                    # Non-blocking - continue pipeline

            # --- Step 6: Packaging (Platform Exports) ---
            if story_output_uri and self.packager_agent:
                audit_steps.append((get_current_timestamp(), "Packaging Started"))
                
                try:
                    pkg_inputs = {
                         "mission_id": mission_id,
                         "image_id": image_id,
                         "heritage_story_uri": story_output_uri,
                         "pricing_recommendation_uri": market_snapshot_uri,
                         "authenticity_report_uri": None,  # Auth validator needs story_claims which may not exist yet
                         "target_platforms": ["etsy", "instagram", "whatsapp"]
                    }
                    pkg_result = self.packager_agent.execute(pkg_inputs)
                    self.logger.info(f"Packager result: {pkg_result}")
                    
                    if pkg_result.get("export_bundle_uri"):
                        created_artifacts.append(pkg_result.get("export_bundle_uri"))
                    if pkg_result.get("export_manifest_uri"):
                        created_artifacts.append(pkg_result.get("export_manifest_uri"))
                except Exception as e:
                    self.logger.error(f"Packager Failed: {e}")
                    audit_errors.append(f"Packager Warning: {e}")

                audit_steps.append((get_current_timestamp(), "Packaging Completed"))

            # --- Step 7: TTS Audio Placeholder ---
            # Generate a placeholder audio file for frontend
            try:
                media_dir = Path(f"{DATA_DIR}/missions/{mission_id}/media")
                media_dir.mkdir(parents=True, exist_ok=True)
                audio_placeholder_path = media_dir / "narration_en.mp3"
                
                # Create empty placeholder if not exists (frontend will show audio unavailable)
                if not audio_placeholder_path.exists():
                    # Write a minimal mp3 header so browser doesn't error on load
                    # This is a tiny valid mp3 (silence)
                    audio_placeholder_path.write_bytes(b'\xff\xfb\x90\x00' * 10)
                    self.logger.info("Created TTS audio placeholder")
                    audit_steps.append((get_current_timestamp(), "TTS Placeholder Created"))
            except Exception as e:
                self.logger.warning(f"TTS placeholder creation failed: {e}")

        except Exception as e:
            # Catch-all for fatal errors (Validation, Classification, or critical crashes)
            self.logger.error(f"Mission Critical Failure: {e}")
            audit_errors.append(str(e))
            status = MissionStatus.FAILED
            
            # Attempt to extract structured error info
            if hasattr(e, "code") and hasattr(e, "message"):
                error_info = e
            else:
                 error_info = get_error_details(ErrorCode.INTERNAL_ERROR, e)
            
            # Cleanup artifacts on failure to prevent orphans
            self._cleanup_artifacts(created_artifacts)
            created_artifacts = [] # Clear list as they are gone
            
            # Return Failure Report
            return self._build_report(
                mission_id=mission_id,
                image_id=image_id,
                status=status,
                start_time=start_time,
                classifier_output=None, # Failed early
                rag_uri=None,
                story_output=None,
                audit_steps=audit_steps,
                audit_errors=audit_errors,
                fallbacks_triggered=True,
                fallback_reasons=[error_info.message],
                error_info=error_info,
                demo_mode=demo_mode,
                story_output_uri=None
            )

        # --- Step 4: Success/Partial Report ---
        return self._build_report(
             mission_id=mission_id,
             image_id=image_id,
             status=status,
             start_time=start_time,
             classifier_output=classifier_output,
             rag_uri=rag_output_uri,
             story_output=story_output,
             audit_steps=audit_steps,
             audit_errors=audit_errors,
             fallbacks_triggered=fallbacks_triggered,
             fallback_reasons=fallback_reasons,
             error_info=None, # Success/Partial doesn't have a top-level fatal error code usually, 
                              # but Partial could if we wanted. For now, Partial is a valid state.
             demo_mode=demo_mode,
             story_output_uri=story_output_uri,
             marketplace_report_dict=marketplace_report_dict
        )

    def _run_with_timeout(self, func: Callable, args: tuple, timeout: int, error_code: ErrorCode) -> Any:
        """Run a function with a timeout using thread executor"""
        try:
            future = self.executor.submit(func, *args)
            return future.result(timeout=timeout)
        except TimeoutError:
            raise self._make_structured_error(ErrorCode.TIMEOUT_EXCEEDED, f"Operation exceeded {timeout}s limit")
        except Exception as e:
            # If it's already structured, re-raise; else wrap
            if hasattr(e, "code"):
                raise e
            raise self._make_structured_error(error_code, str(e))

    def _make_structured_error(self, code: ErrorCode, msg: str):
        """Helper to create exception with structured data"""
        # validate_image() returns string codes; normalize to ErrorCode when possible
        if not isinstance(code, ErrorCode):
            try:
                code = ErrorCode(str(code))
            except Exception:
                code = ErrorCode.INTERNAL_ERROR

        details = get_error_details(code)
        # Create a dynamic exception with added fields
        err = Exception(details.message + f": {msg}")
        err.code = code
        err.message = details.message + f": {msg}"
        err.suggested_action = details.suggested_action
        return err

    def _cleanup_artifacts(self, artifacts: List[str]):
        """Delete artifacts if mission failed"""
        for uri in artifacts:
            try:
                # Convert URI to path if needed (assuming file:// or absolute path)
                if uri.startswith("file:///"):
                    path = Path(uri.replace("file:///", ""))
                else:
                    path = Path(uri)
                    
                if path.exists():
                    os.remove(path)
                    self.logger.info(f"Cleaned up artifact: {path}")
            except Exception as e:
                self.logger.warning(f"Failed to cleanup artifact {uri}: {e}")

    def _build_report(
        self, mission_id, image_id, status, start_time, classifier_output, rag_uri, 
        story_output, audit_steps, audit_errors, fallbacks_triggered, fallback_reasons, error_info, demo_mode,
        story_output_uri=None, marketplace_report_dict=None
    ) -> MissionReport:
        end_time = get_current_timestamp()
        
        # Extract Story Data
        story_text = ""
        citations = []
        story_conf = "LOW"
        hedging = False
        llm_backend_used = None
        llm_fallback_reason = None
        story_generation_status = None
        
        if story_output:
            story_text = story_output.get("story_text", "")
            citations = story_output.get("citations", [])
            story_conf = story_output.get("confidence_level", "LOW")
            hedging = story_output.get("hedging_used", False)
            story_generation_status = story_output.get("status")
            
            # Extract LLM backend metadata (CRITICAL for transparency)
            llm_backend_used = story_output.get("llm_backend_used")
            llm_fallback_reason = story_output.get("llm_fallback_reason")
            
            # Validate story text is not empty
            if not story_text or not story_text.strip():
                status = MissionStatus.PARTIAL
                fallbacks_triggered = True
                fallback_reasons.append("Story text empty or whitespace only")
                story_text = "Analysis complete, but story generation produced no content."
        elif status == MissionStatus.PARTIAL and not story_output:
            story_text = "Analysis partially complete. Detailed narrative unavailable."
            
        # Extract Classification Data
        pred_class = "UNKNOWN"
        conf_score = 0.0
        dec_type = "UNKNOWN"
        
        if classifier_output:
            pred_class = classifier_output.predicted_class.value if hasattr(classifier_output.predicted_class, 'value') else str(classifier_output.predicted_class)
            conf_score = classifier_output.confidence_score
            dec_type = classifier_output.decision_type.value if hasattr(classifier_output.decision_type, 'value') else str(classifier_output.decision_type)

        # Convert audit steps to simple list for serialization
        steps_list = [f"{ts} - {step}" for ts, step in audit_steps]

        # Retrieval quality summary (best-effort) for MissionReport
        retrieval_quality_summary = None
        if rag_uri:
            try:
                with open(rag_uri, "r", encoding="utf-8") as f:
                    rag_payload = json.load(f)
                if isinstance(rag_payload, dict):
                    retrieval_quality_summary = rag_payload.get("retrieval_quality")
            except Exception as e:
                audit_errors.append(f"Failed to load retrieval_quality from rag_uri: {e}")
        
        audit_trail = MissionAuditTrail(
            execution_start_time=start_time,
            execution_end_time=end_time,
            steps_completed=steps_list,
            errors_encountered=audit_errors,
            agent_versions={
                 "MissionOrchestrator": self.AGENT_VERSION,
                 "CraftClassifier": "v1.0",
                 "RAGRetriever": self.rag_agent.AGENT_VERSION if self.rag_agent else "N/A",
                 "StoryGen": self.story_agent.AGENT_VERSION if self.story_agent else "N/A"
            }
        )
        
        report = MissionReport(
            mission_id=mission_id,
            image_id=image_id,
            status=status.value,
            created_at=end_time,
            predicted_class=pred_class,
            confidence_score=conf_score,
            decision_type=dec_type,
            rag_retrieval_uri=rag_uri,
            retrieval_quality_summary=retrieval_quality_summary,
            story_text=story_text,
            citations=citations,
            story_confidence_level=story_conf,
            hedging_used=hedging,
            story_generation_status=story_generation_status,
            story_output_uri=story_output_uri,
            fallbacks_triggered=fallbacks_triggered,
            fallback_reasons=fallback_reasons,
            demo_mode=demo_mode,  # Deprecated, kept for compatibility
            llm_backend_used=llm_backend_used,  # NEW: LLM transparency
            llm_fallback_reason=llm_fallback_reason,  # NEW: LLM transparency
            marketplace_report=marketplace_report_dict, # NEW: Marketplace Phase
            audit_trail=audit_trail,
            error_code=(error_info.code.value if (error_info and hasattr(error_info.code, "value")) else (str(error_info.code) if error_info else None)),
            error_message=error_info.message if error_info else None,
            suggested_action=error_info.suggested_action if error_info else None
        )
        
        # Persist
        try:
            mission_dir = Path(f"{DATA_DIR}/missions/{mission_id}")
            mission_dir.mkdir(parents=True, exist_ok=True)
            report_path = mission_dir / "mission_report.json"
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(report.model_dump(), f, indent=2)
            self.logger.info(f"Saved MissionReport: {report_path}")
        except Exception as e:
            self.logger.error(f"Failed to save MissionReport: {e}")
            
        return report
