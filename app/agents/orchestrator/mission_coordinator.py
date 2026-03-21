
import logging
import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4
from typing import Dict, Any, Optional

from app.utils.error_types import MissionStatus, ErrorCode
from app.agents.schemas import AgentStatus, get_current_timestamp, MissionInput
from app.agents.mission_report_schema import MissionReport

from app.agents.orchestrator.agent_container import AgentContainer
from app.agents.orchestrator.audit_logger import AuditLogger
from app.agents.artifact_manager import ArtifactManager

from craft_classifier_agent.contract import AgentInput as ClassifierInput

logger = logging.getLogger(__name__)

# Constants
TIMEOUT_CLASSIFICATION = 60
TIMEOUT_RAG = 30

class MissionCoordinator:
    """
    Coordinates the execution of a mission workflow.
    """
    
    def __init__(
        self,
        container: AgentContainer,
        artifact_manager: ArtifactManager,
        data_dir: str
    ):
        self.container = container
        self.artifact_manager = artifact_manager
        self.data_dir = Path(data_dir)
        
    async def run_mission(self, input_data: MissionInput) -> MissionReport:
        """
        Execute the mission workflow.
        """
        mission_id = input_data.mission_id
        image_path = input_data.image_path
        user_hints = input_data.user_hints
        
        audit = AuditLogger(mission_id)
        start_time = get_current_timestamp()
        image_id = str(uuid4())
        created_artifacts = []
        
        # State
        classifier_output = None
        rag_output_uri = None
        confirmed_facts = None

        logger.info(f"Starting Mission {mission_id}")

        try:
            # --- Step 0.5: Save Input Image ---
            audit.log_step("Saving Input Image")
            input_image_artifact = self.artifact_manager.copy_file_artifact(
                mission_id=mission_id,
                agent_name="ingest",
                source_path=Path(image_path),
                dest_filename="input_image.jpg"
            )
            created_artifacts.append(str(input_image_artifact))
            
            # --- Step 1: Classification ---
            audit.log_step("Classification Started")
            
            with open(image_path, "rb") as f:
                image_data = f.read()
                
            c_input = ClassifierInput(
                image_id=uuid4(), 
                image_data=image_data,
                user_hints=user_hints or {}
            )
            
            # Using asyncio.wait_for as _run_agent_safely
            try:
                classifier_output = await asyncio.wait_for(
                    self.container.classifier.classify(c_input), 
                    timeout=TIMEOUT_CLASSIFICATION
                )
            except asyncio.TimeoutError:
                raise Exception(f"Classification timed out after {TIMEOUT_CLASSIFICATION}s")
            
            audit.log_step("Classification Completed")
            
            # Track agent version
            audit.log_agent_version("CraftClassifierAgent", getattr(self.container.classifier, 'AGENT_VERSION', 'unknown'))
            
            # Save Vision Artifact
            vision_data = {
                "predicted_class": str(classifier_output.predicted_class),
                "confidence_score": classifier_output.confidence_score,
                "decision_type": str(classifier_output.decision_type),
                "decision_reason": classifier_output.decision_reason,
                "created_at": get_current_timestamp()
            }
            vision_path = self.artifact_manager.save_artifact(
                mission_id, "vision", "vision_output.json", vision_data, validate=False
            )
            created_artifacts.append(str(vision_path))
            
            # --- Step 1.3: Visual Grounding (Nova Lite) ---
            grounding_output = None
            if self.container.visual_grounding:
                audit.log_step("Visual Grounding Started")
                try:
                    grounding_inputs = {
                        "mission_id": mission_id,
                        "image_path": image_path
                    }
                    grounding_result = await self.container.visual_grounding.run(
                        grounding_inputs, mission_id=mission_id
                    )
                    grounding_output = self._extract_output(grounding_result)
                    
                    confirmed_facts = self._build_confirmed_facts(
                        grounding_output
                    )
                    logger.info(
                        f"[Confirmed Facts] Contract built: "
                        f"{len(confirmed_facts.get('confirmed_present', []))} "
                        f"confirmed entities"
                        if confirmed_facts else 
                        "[Confirmed Facts] No grounding data available"
                    )
                    
                    if grounding_output.get("visual_grounding_uri"):
                        created_artifacts.append(grounding_output["visual_grounding_uri"])
                    
                    audit.log_step("Visual Grounding Completed")
                    audit.log_agent_version(
                        "VisualGroundingAgent",
                        getattr(self.container.visual_grounding, 'AGENT_VERSION', 'unknown')
                    )
                except Exception as e:
                    audit.log_error(e, "VisualGroundingAgent")


            # --- Step 2: RAG Retrieval ---
            audit.log_step("RAG Retrieval Started")
            
            rag_inputs = {
                "mission_id": mission_id,
                "image_id": image_id,
                "craft_classifier_output": vision_data,
                "confirmed_facts": confirmed_facts,
                "k": 5
            }
            
            try:
                rag_result = await asyncio.wait_for(
                    self.container.rag.run(rag_inputs),
                    timeout=TIMEOUT_RAG
                )
            except asyncio.TimeoutError:
                raise Exception(f"RAG Retrieval timed out after {TIMEOUT_RAG}s")
            
            rag_output = self._extract_output(rag_result)
            rag_output_uri = rag_output.get("rag_retrieval_uri")
            
            if rag_output.get("no_matches"):
                audit.trigger_fallback("RAG: No matches found")
                audit.set_status(MissionStatus.PARTIAL)
                
            audit.log_step("RAG Retrieval Completed")

            # Track agent version
            audit.log_agent_version("RAGRetrieverAgent", getattr(self.container.rag, 'AGENT_VERSION', 'unknown'))
            
            # Save RAG Artifact
            rag_path = self.artifact_manager.save_artifact(
                mission_id, "rag", "rag_retrieval.json", rag_output, validate=False
            )
            created_artifacts.append(str(rag_path))
            
            if audit.status != MissionStatus.FAILED:
                audit.set_status(MissionStatus.SUCCESS if not audit.status == MissionStatus.PARTIAL else MissionStatus.PARTIAL)
        
        except Exception as e:
            audit.log_error(e, "Crucial Step Failed")
            audit.set_status(MissionStatus.FAILED)
        
        # Build Report
        report = MissionReport(
            mission_id=mission_id,
            image_id=image_id,
            status=audit.status,
            created_at=start_time,
            predicted_class=str(classifier_output.predicted_class) if classifier_output and hasattr(classifier_output, 'predicted_class') else "Unknown",
            confidence_score=classifier_output.confidence_score if classifier_output and hasattr(classifier_output, 'confidence_score') else 0.0,
            decision_type=str(classifier_output.decision_type) if classifier_output and hasattr(classifier_output, 'decision_type') else "UNKNOWN",
            rag_retrieval_uri=rag_output_uri,
            story_output_uri=None,
            story_text=None,
            marketplace_report=None,
            market_snapshot_uri=None,
            created_artifacts=created_artifacts,
            audit_trail=audit.get_audit_report()
        )
        
        # Save Final Report
        self.artifact_manager.save_artifact(
            mission_id, "", "mission_report.json", report.model_dump(), validate=False
        )
        
        return report

    async def generate_listing_from_interview(
        self, mission_id: str, interview_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate a listing draft from interview data.
        
        Loads the existing mission report to retrieve craft_identity and
        story_text, then delegates to ListingContentAssistant.generate_draft().
        """
        logger.info(f"[Interview->Listing] Generating listing from interview for mission {mission_id}")

        # 1. Load existing mission report for craft context
        report_path = self.data_dir / "missions" / mission_id / "mission_report.json"
        craft_identity = "Unknown"
        story_text = ""

        if report_path.exists():
            try:
                with open(report_path, "r", encoding="utf-8") as f:
                    report_data = json.load(f)
                craft_identity = report_data.get("predicted_class", "Unknown")
                story_text = report_data.get("story_text", "") or ""
                logger.info(f"[Interview->Listing] Loaded mission report: craft={craft_identity}")
            except Exception as e:
                logger.warning(f"[Interview->Listing] Failed to load mission report: {e}")
        else:
            logger.warning(f"[Interview->Listing] No mission report found at {report_path}")

        # 2. Load visual grounding data (if available)
        grounding_output = None
        confirmed_facts = None
        grounding_path = (
            self.data_dir / "missions" / 
            mission_id / "visualgrounding" / 
            "visual_grounding.json"
        )
        if grounding_path.exists():
            try:
                with open(grounding_path, "r", encoding="utf-8") as f:
                    grounding_data = json.load(f)
                grounding_output = {"grounding_data": grounding_data}
                confirmed_facts = self._build_confirmed_facts(grounding_output)
                logger.info(
                    f"[Interview->Listing] Loaded grounding data: "
                    f"{len(confirmed_facts.get('confirmed_present', []))} confirmed entities"
                    if confirmed_facts else
                    "[Interview->Listing] No confirmed facts from grounding"
                )
            except Exception as e:
                logger.warning(f"[Interview->Listing] Failed to load grounding data: {e}")

        # 3. Build interview context string from interview answers
        interview_context = ""
        if interview_data:
            answers = interview_data.get("answers", [])
            if answers:
                parts = []
                for ans in answers:
                    q = ans.get("question", "")
                    a = ans.get("answer", "") or ans.get("english", "")
                    if q and a:
                        parts.append(f"Q: {q}\nA: {a}")
                if parts:
                    interview_context = "\n\n".join(parts)
                    logger.info(
                        f"[Interview->Listing] Built interview context: "
                        f"{len(parts)} Q&A pairs, {len(interview_context)} chars"
                    )

        # 4. Build minimal readiness report
        from app.schemas.marketplace_readiness import MarketplaceReadinessReport
        minimal_readiness = MarketplaceReadinessReport(
            eligibility_summary={"status": "eligible", "reasoning": []},
            readiness_level="HIGH",
            readiness_description="Interview-based generation",
            checklist=[], suggested_next_steps=[], positive_signals=[],
            metadata_mapping={}, decision_trace={}, assumptions_and_limits=[],
            agent_version="1.0.0"
        )

        # 5. Filter story against confirmed facts
        # Removes hallucinated visual elements 
        # before they contaminate listing generation
        filtered_story = self._filter_story_against_facts(
            story_text,
            confirmed_facts
        )

        logger.info(
            f"[Interview->Listing] Original story: "
            f"{len(story_text)} "
            f"chars. Filtered story: "
            f"{len(filtered_story)} chars."
        )

        # 6. Generate listing draft via ListingContentAssistant
        if not self.container.listing_assistant:
            raise Exception("ListingContentAssistant not available")

        listing_result = await (
            self.container.listing_assistant
            .generate_draft(
                craft_identity=craft_identity,
                validated_story=filtered_story,
                readiness_report=minimal_readiness,
                interview_context=interview_context,
                interview_data=interview_data,
                visual_grounding_data=grounding_output,
                confirmed_facts=confirmed_facts
            )
        )

        listing_draft = listing_result

        # 7. Save listing draft artifact
        listing_path = self.artifact_manager.save_artifact(
            mission_id, "listing", "draft.json",
            listing_draft.model_dump(), validate=False
        )
        logger.info(f"[Interview->Listing] Draft saved to {listing_path}")

        return listing_draft.model_dump()

    @staticmethod
    def _build_confirmed_facts(grounding_output: dict) -> dict | None:
        """
        Extracts a structured confirmed facts contract from raw 
        Nova Lite visual grounding output.
        Pure Python. No LLM. No inference. No gap-filling.
        Returns None if grounding_output is None or empty.
        """
        if not grounding_output:
            return None

        # Handle both wrapped and unwrapped grounding data
        grounding_data = grounding_output.get(
            "grounding_data", grounding_output
        )

        if not grounding_data:
            return None

        # Build confirmed_present from all non-character 
        # visual elements
        confirmed_present = []
        for field in [
            "main_subjects",
            "objects",
            "animals", 
            "symbols",
            "architectural_elements"
        ]:
            values = grounding_data.get(field, [])
            if isinstance(values, list):
                confirmed_present.extend(
                    [v for v in values if v and 
                         isinstance(v, str)]
                )
        
        # Remove duplicates while preserving insertion order
        confirmed_present = list(
            dict.fromkeys(confirmed_present)
        )

        return {
            "confirmed_present": confirmed_present,
            "visible_characters": grounding_data.get(
                "visible_characters", []
            ),
            "confirmed_style": grounding_data.get(
                "artform_visual_style_observed", ""
            ),
            "confirmed_colors": grounding_data.get(
                "color_palette", []
            ),
            "confidence_notes": grounding_data.get(
                "confidence_notes", ""
            ),
            "background": grounding_data.get(
                "background_description", ""
            ),
            "composition": grounding_data.get(
                "composition_notes", ""
            ),
            "visual_density": grounding_data.get(
                "visual_density", ""
            )
        }

    
    def _extract_output(self, result: Any) -> Dict[str, Any]:
        """Normalize agent output."""
        if isinstance(result, dict):
            return result.get("output", result)
        return result

    def _filter_story_against_facts(
        self,
        story_text: str,
        confirmed_facts: dict | None
    ) -> str:
        """
        Removes sentences containing visual 
        elements not in confirmed_present.
        Last line of defence before listing 
        generation receives the story.
        """
        if not confirmed_facts:
            return story_text
        
        confirmed_present = [
            e.lower() for e in 
            confirmed_facts.get(
                "confirmed_present", []
            )
        ]
        
        if not confirmed_present:
            return story_text
        
        # These must be in confirmed_present 
        # to be mentioned in the story
        high_risk_entities = [
            "radha", "gopis", "gopi",
            "cow", "cows", "yamuna",
            "gopika", "gopikas",
            "river bank", "riverbank"
        ]
        
        import re
        sentences = re.split(
            r'(?<=[.!?])\s+',
            story_text
        )
        
        filtered = []
        removed = []
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            
            # Check if sentence contains 
            # a high risk entity
            risky_entities_found = [
                risk for risk in high_risk_entities
                if risk in sentence_lower
            ]
            
            if risky_entities_found:
                heritage_keywords = [
                    "vallabhacharya",
                    "pushti marg",
                    "nathdwara",
                    "1671",
                    "svarup seva",
                    "temple backdrop",
                    "16th century",
                    "devotional sect",
                    "pichwai originated",
                ]
                is_heritage = any(
                    kw in sentence.lower()
                    for kw in heritage_keywords
                )
                
                if is_heritage:
                    filtered.append(sentence)
                    continue
                
                any_confirmed = any(
                    any(risk in cp 
                        for cp in confirmed_present)
                    for risk in risky_entities_found
                )
                
                if not any_confirmed:
                    removed.append(sentence)
                    logger.warning(
                        f"[Story Filter] Removed "
                        f"sentence with unconfirmed "
                        f"entities "
                        f"{risky_entities_found}: "
                        f"{sentence[:80]}..."
                    )
                    continue
            
            filtered.append(sentence)
        
        if removed:
            logger.warning(
                f"[Story Filter] Total removed: "
                f"{len(removed)} sentences "
                f"containing unconfirmed visual "
                f"elements."
            )
        
        return " ".join(filtered)
