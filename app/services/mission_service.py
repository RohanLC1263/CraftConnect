
import logging
import shutil
import os
import json
from pathlib import Path
from uuid import uuid4
from typing import Dict, Any, TYPE_CHECKING

from fastapi import UploadFile
from app.core.supabase import supabase

if TYPE_CHECKING:
    from app.agents.mission_orchestrator import MissionOrchestratorAgent

logger = logging.getLogger("mission_service")

# Ensure temp dir exists
TEMP_DIR = Path("data/temp")
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# Legacy agent data dir (to clean up)
DATA_DIR = Path(os.getenv("CRAFTCONNECT_DATA_DIR", "data"))


async def create_mission_record(user_id: str, title: str = "New Mission") -> str:
    """Creates initial DB record and returns ID"""
    mission_id = str(uuid4())
    try:
        new_mission = {
            "id": mission_id,
            "owner_id": user_id,
            "title": title,
            "status": "pending",
            "result_json": {}
        }
        supabase.table("missions").insert(new_mission).execute()
        return mission_id
    except Exception as e:
        logger.error(f"DB Insert Failed: {e}")
        raise e

async def upload_mission_input(mission_id: str, user_id: str, local_image_path: Path) -> str:
    """Synchronously upload input image and return public URL"""
    input_storage_path = f"{user_id}/{mission_id}/input.jpg"
    try:
        with open(local_image_path, "rb") as f:
            supabase.storage.from_("missions").upload(input_storage_path, f)
        
        input_url = supabase.storage.from_("missions").get_public_url(input_storage_path)
        
        # Update DB immediately
        supabase.table("missions").update({
            "input_image_url": input_url
        }).eq("id", mission_id).execute()
        
        return input_url
    except Exception as e:
        logger.error(f"Failed to upload input image: {e}")
        raise e

async def execute_mission(
    mission_id: str,
    user_id: str,
    local_image_path: Path,
    orchestrator: "MissionOrchestratorAgent"
) -> Dict[str, Any]:
    """
    Background Task:
    1. Run Agent
    2. Upload Artifacts -> Storage
    3. Update DB Record
    """
    
    # 0. Idempotency Check FIRST (before setting processing)
    try:
        current_record = supabase.table("missions").select("status, result_json").eq("id", mission_id).single().execute()
        if current_record.data:
            current_status = current_record.data.get("status")
            if current_status == "completed":
                logger.info(f"Mission {mission_id} already completed. Returning cached result.")
                return current_record.data.get("result_json")
            if current_status == "processing":
                logger.warning(f"Mission {mission_id} already in processing state. Skipping duplicate.")
                return {"status": "processing", "message": "Mission is already running"}
    except Exception as e:
        logger.warning(f"Idempotency check failed: {e}")

    # 1. Update status to processing (only if not already completed/processing)
    try:
        supabase.table("missions").update({"status": "processing"}).eq("id", mission_id).execute()
    except Exception:
        pass

    # Note: Input image is now pre-uploaded synchronously in start_mission.
    # Agents read from local_image_path which is still valid in this context.

    # 1. Run Orchestrator
    try:
        from app.agents.schemas import MissionInput
        
        # P0-4: Direct await for async orchestrator using Strict Typing
        mission_input = MissionInput(
            mission_id=mission_id,
            image_path=str(local_image_path)
        )
        report = await orchestrator.run_mission(mission_input)
        result = report.model_dump()
        status = "completed"
    except Exception as e:
        logger.error(f"Orchestrator failed: {e}")
        result = {"error": str(e)}
        status = "failed"

    # 2. Upload Derived Artifacts
    legacy_mission_dir = DATA_DIR / "missions" / mission_id
    
    if legacy_mission_dir.exists():
        for root, dirs, files in os.walk(legacy_mission_dir):
            for filename in files:
                file_path = Path(root) / filename
                rel_path = file_path.relative_to(legacy_mission_dir)
                storage_key = f"{user_id}/{mission_id}/{rel_path.as_posix()}"
                
                try:
                    with open(file_path, "rb") as f:
                         supabase.storage.from_("missions").upload(storage_key, f)
                except Exception as e:
                    logger.warning(f"Failed to upload artifact {filename}: {e}")

    # 3. Update DB Record
    try:
        supabase.table("missions").update({
            "status": status,
            "result_json": result
        }).eq("id", mission_id).execute()
    except Exception as e:
        logger.error(f"DB Update Failed: {e}")
    
    # Cleanup - DISABLED for debugging
    # mission_temp = local_image_path.parent
    # try:
    #     shutil.rmtree(mission_temp, ignore_errors=True)
    #     if legacy_mission_dir.exists():
    #         shutil.rmtree(legacy_mission_dir, ignore_errors=True)
    # except Exception as e:
    #     logger.warning(f"Cleanup failed: {e}")

    return result
