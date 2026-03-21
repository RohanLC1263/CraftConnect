"""
Artifact Manager for CraftConnect Agent System

Handles mission directory creation, artifact storage, versioning, and validation.
All artifacts are immutable once written.
"""

import json
import logging
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Type
from pydantic import BaseModel, ValidationError

from app.agents.schemas import (
    ImageRecord, VisionOutput, RAGRetrieval, StoryClaims, StoryProvenance,
    AuthenticityReport,
    ExportManifest, QAReport,
    MissionAuditTrail, HITLReviewItem, HumanEditPatch, get_current_timestamp
)

logger = logging.getLogger(__name__)

# Issue 14: Use env variable for base directory
DATA_DIR = os.getenv("CRAFTCONNECT_DATA_DIR", "data")


class ArtifactManager:
    """
    Centralized artifact storage and versioning manager.
    
    Directory structure:
    data/missions/{mission_id}/
        ├── ingest/
        │   └── image_record.json
        ├── vision/
        │   ├── vision_output.json
        │   └── attention_overlay.png
        ├── rag/
        │   └── rag_retrieval.json
        ├── story/
        │   ├── heritage_story.md
        │   ├── story_claims.json
        │   └── story_provenance.json
        ├── auth/
        │   └── authenticity_report.json
        ├── packager/
        │   ├── export_bundle.zip
        │   └── export_manifest.json
        ├── qa/
        │   ├── qa_report.json
        │   └── qa_screenshots.zip
        ├── hitl/
        │   ├── human_edits.patch.json
        │   └── review_notes.txt
        └── mission_audit_trail.json
    """
    
    # Schema mapping for validation
    SCHEMA_MAP: Dict[str, Type[BaseModel]] = {
        "image_record": ImageRecord,
        "vision_output": VisionOutput,
        "rag_retrieval": RAGRetrieval,
        "story_claims": StoryClaims,
        "story_provenance": StoryProvenance,
        "authenticity_report": AuthenticityReport,
        "export_manifest": ExportManifest,
        "qa_report": QAReport,
        "mission_audit_trail": MissionAuditTrail,
        "hitl_review_item": HITLReviewItem,
        "human_edit_patch": HumanEditPatch,
    }
    
    def __init__(self, base_dir: str = None):
        # Issue 14: Default to env-configured DATA_DIR/missions
        if base_dir is None:
            base_dir = os.path.join(DATA_DIR, "missions")
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"ArtifactManager initialized with base_dir: {self.base_dir}")
    
    def create_mission_directory(self, mission_id: str) -> Path:
        """Create mission directory structure"""
        mission_dir = self.base_dir / mission_id
        
        if mission_dir.exists():
            logger.warning(f"Mission directory already exists: {mission_id}")
            return mission_dir
        
        # Create subdirectories
        subdirs = [
            "ingest", "vision", "rag", "story", "auth",
            "market", "packager", "media", "qa", "hitl"
        ]
        
        for subdir in subdirs:
            (mission_dir / subdir).mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Created mission directory: {mission_id}")
        return mission_dir
    
    def _save_atomic(self, path: Path, content: Any, mode: str = "w", is_json: bool = False, is_binary: bool = False) -> None:
        """
        Helper to atomically save a file using tempfile + os.replace.
        Prevents partial writes on crash.
        """
        dir_name = path.parent
        dir_name.mkdir(parents=True, exist_ok=True)
        
        # Create temp file in the same directory to ensure atomic move is possible (same filesystem)
        import tempfile
        prefix = f".tmp_{path.name}_"
        
        try:
            with tempfile.NamedTemporaryFile(mode, delete=False, dir=dir_name, prefix=prefix, suffix=".tmp", encoding="utf-8") as tmp:
                if is_json:
                    json.dump(content, tmp, ensure_ascii=False, indent=2) # type: ignore - mode will be 'w'
                elif is_binary:
                    tmp.write(content) # type: ignore - content is bytes, mode 'wb'
                else:
                    tmp.write(content) # type: ignore - content is str, mode 'w'
                tmp_path = Path(tmp.name)
                
            # Atomic replacement
            os.replace(tmp_path, path)
            logger.debug(f"Atomically wrote to {path}")
            
        except Exception as e:
            # Cleanup temp file if it exists and wasn't renamed
            if 'tmp_path' in locals() and tmp_path.exists():
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
            raise e

    def save_artifact(
        self,
        mission_id: str,
        agent_name: str,
        artifact_name: str,
        data: Dict[str, Any],
        validate: bool = True
    ) -> Path:
        """
        Save artifact to mission directory using atomic write.
        """
        mission_dir = self.base_dir / mission_id
        if not mission_dir.exists():
            self.create_mission_directory(mission_id)
        
        # Validate if requested
        if validate:
            schema_key = artifact_name.replace(".json", "")
            if schema_key in self.SCHEMA_MAP:
                try:
                    self.SCHEMA_MAP[schema_key](**data)
                    logger.debug(f"Artifact validated: {artifact_name}")
                except ValidationError as e:
                    logger.error(f"Artifact validation failed for {artifact_name}: {e}")
                    raise ValueError(f"Artifact validation failed: {e}")
        
        # Save artifact atomically
        artifact_path = mission_dir / agent_name / artifact_name
        self._save_atomic(artifact_path, data, mode="w", is_json=True)
        
        logger.info(f"Saved artifact: {artifact_path}")
        return artifact_path
    
    def save_text_artifact(
        self,
        mission_id: str,
        agent_name: str,
        filename: str,
        content: str
    ) -> Path:
        """Save text artifact atomically"""
        mission_dir = self.base_dir / mission_id
        if not mission_dir.exists():
            self.create_mission_directory(mission_id)
        
        artifact_path = mission_dir / agent_name / filename
        self._save_atomic(artifact_path, content, mode="w")
        
        logger.info(f"Saved text artifact: {artifact_path}")
        return artifact_path
    
    def save_binary_artifact(
        self,
        mission_id: str,
        agent_name: str,
        filename: str,
        data: bytes
    ) -> Path:
        """Save binary artifact atomically"""
        mission_dir = self.base_dir / mission_id
        if not mission_dir.exists():
            self.create_mission_directory(mission_id)
        
        artifact_path = mission_dir / agent_name / filename
        self._save_atomic(artifact_path, data, mode="wb", is_binary=True)
        
        logger.info(f"Saved binary artifact: {artifact_path}")
        return artifact_path
    
    def copy_file_artifact(
        self,
        mission_id: str,
        agent_name: str,
        source_path: Path,
        dest_filename: Optional[str] = None
    ) -> Path:
        """Copy existing file to mission directory"""
        mission_dir = self.base_dir / mission_id
        if not mission_dir.exists():
            self.create_mission_directory(mission_id)
        
        filename = dest_filename or source_path.name
        artifact_path = mission_dir / agent_name / filename
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.copy2(source_path, artifact_path)
        logger.info(f"Copied artifact: {source_path} -> {artifact_path}")
        return artifact_path
    
    def load_artifact(
        self,
        mission_id: str,
        agent_name: str,
        artifact_name: str
    ) -> Dict[str, Any]:
        """Load artifact from mission directory"""
        artifact_path = self.base_dir / mission_id / agent_name / artifact_name
        
        if not artifact_path.exists():
            raise FileNotFoundError(f"Artifact not found: {artifact_path}")
        
        with open(artifact_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        logger.debug(f"Loaded artifact: {artifact_path}")
        return data
    
    def load_text_artifact(
        self,
        mission_id: str,
        agent_name: str,
        filename: str
    ) -> str:
        """Load text artifact"""
        artifact_path = self.base_dir / mission_id / agent_name / filename
        
        if not artifact_path.exists():
            raise FileNotFoundError(f"Artifact not found: {artifact_path}")
        
        with open(artifact_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        logger.debug(f"Loaded text artifact: {artifact_path}")
        return content
    
    def get_artifact_path(
        self,
        mission_id: str,
        agent_name: str,
        artifact_name: str
    ) -> Path:
        """Get path to artifact (for URI references)"""
        return self.base_dir / mission_id / agent_name / artifact_name
    
    def artifact_exists(
        self,
        mission_id: str,
        agent_name: str,
        artifact_name: str
    ) -> bool:
        """Check if artifact exists"""
        return self.get_artifact_path(mission_id, agent_name, artifact_name).exists()
    
    def list_mission_artifacts(self, mission_id: str) -> Dict[str, list]:
        """List all artifacts for a mission"""
        mission_dir = self.base_dir / mission_id
        
        if not mission_dir.exists():
            return {}
        
        artifacts = {}
        for agent_dir in mission_dir.iterdir():
            if agent_dir.is_dir():
                artifacts[agent_dir.name] = [
                    f.name for f in agent_dir.iterdir() if f.is_file()
                ]
        
        return artifacts
    
    def get_mission_dir(self, mission_id: str) -> Path:
        """Get mission directory path"""
        return self.base_dir / mission_id
    
    def validate_artifact_file(
        self,
        artifact_path: Path,
        schema_key: str
    ) -> bool:
        """Validate an artifact file against schema"""
        if schema_key not in self.SCHEMA_MAP:
            logger.warning(f"No schema found for: {schema_key}")
            return False
        
        try:
            with open(artifact_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self.SCHEMA_MAP[schema_key](**data)
            return True
        except (ValidationError, json.JSONDecodeError) as e:
            logger.error(f"Validation failed for {artifact_path}: {e}")
            return False


# Global instance
_artifact_manager: Optional[ArtifactManager] = None


def get_artifact_manager() -> ArtifactManager:
    """Get global artifact manager instance"""
    global _artifact_manager
    if _artifact_manager is None:
        _artifact_manager = ArtifactManager()
    return _artifact_manager
