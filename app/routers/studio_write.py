import os
import json
import time
import shutil
import logging
import re
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, HTTPException, BackgroundTasks, Security, Depends, status, Query
# Remove APIKeyHeader
from pydantic import BaseModel
from app.agents.schemas import get_current_timestamp
from app.config import global_state

# Auth Imports
from app.core.auth import get_current_user, AuthenticatedUser
from app.core.supabase import supabase

# Create router
router = APIRouter()

# Data Directory (Should be same as main.py)
DATA_DIR = os.getenv("CRAFTCONNECT_DATA_DIR", "data")

logger = logging.getLogger("studio_write")

# --- Helper: Ownership Check ---
def verify_ownership(mission_id: str, user: AuthenticatedUser):
    """
    Verify that the current user owns the mission.
    Raises 403 or 404.
    """
    if user.is_admin:
        return True
        
    try:
        # Check DB
        res = supabase.table("missions").select("owner_id").eq("id", mission_id).execute()
        if not res.data:
            # If not in DB, check if it exists on disk (Legacy/Migration case)
            # If strictly DB-first now:
            pass 
            # Ideally we fail if not in DB, but for robustness with existing files:
            # We can't verify owner of a file-only mission easily without DB.
            # Assume strict DB mode since we ran RESET_DB.
            raise HTTPException(status_code=404, detail="Mission not found in registry")
            
        owner = res.data[0]["owner_id"]
        if owner != user.user_id:
            raise HTTPException(status_code=403, detail="Unauthorized: You do not own this mission")
        return True
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ownership verification failed: {e}")
        raise HTTPException(status_code=500, detail="Authorization check failed")

class ProfileUpdate(BaseModel):
    # Flexible schema to allow partial updates to any section
    profile: Dict[str, Any]

class DraftUpdate(BaseModel):
    # Flexible schema for draft updates
    draft: Dict[str, Any]

def _get_mission_dir(mission_id: str) -> str:
    # Issue 7: Path Traversal Prevention
    if not re.match(r"^[a-zA-Z0-9_\-]+$", mission_id):
        raise HTTPException(status_code=400, detail="Invalid mission ID format")
        
    path = os.path.join(DATA_DIR, "missions", mission_id)
    # Double check resoluton
    if not os.path.abspath(path).startswith(os.path.abspath(os.path.join(DATA_DIR, "missions"))):
         raise HTTPException(status_code=400, detail="Invalid path resolution")

    if not os.path.exists(path):
        # We checked DB earlier, but if FS is missing, 404
        raise HTTPException(status_code=404, detail="Mission directory not found")
    return path

def _ensure_not_locked(mission_dir: str):
    # Check if mission is in CURATED_CATALOG state
    report_path = os.path.join(mission_dir, "mission_report.json")
    if os.path.exists(report_path):
        try:
            with open(report_path, "r") as f:
                report = json.load(f)
                if report.get("status") == "CURATED_CATALOG":
                    raise HTTPException(status_code=403, detail="MISSION_LOCKED: Mission is sealed and cannot be edited.")
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=409,
                detail="MISSION_STATE_INVALID: mission_report.json is corrupted. Fix report before editing."
            )


def _is_locked(mission_dir: str) -> bool:
    report_path = os.path.join(mission_dir, "mission_report.json")
    if not os.path.exists(report_path):
        return False
    try:
        with open(report_path, "r") as f:
            report = json.load(f)
            return report.get("status") == "CURATED_CATALOG"
    except Exception:
        return False

def _delete_upload_files(mission_id: str) -> List[str]:
    deleted: List[str] = []
    uploads_dir = os.path.join(DATA_DIR, "uploads")
    if not os.path.exists(uploads_dir):
        return deleted
    try:
        for filename in os.listdir(uploads_dir):
            if filename.startswith(mission_id):
                file_path = os.path.join(uploads_dir, filename)
                try:
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                        deleted.append(file_path)
                except Exception:
                    continue
    except Exception:
        return deleted
    return deleted

@router.patch("/api/mission/{mission_id}/artisan/profile")
async def update_artisan_profile(
    mission_id: str, 
    update: ProfileUpdate,
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Persist edits to the Artisan Trust Profile.
    Updates /data/missions/{id}/artisan/profile.json
    """
    verify_ownership(mission_id, user)
    mission_dir = _get_mission_dir(mission_id)
    _ensure_not_locked(mission_dir)
    
    profile_path = os.path.join(mission_dir, "artisan", "profile.json")
    if not os.path.exists(profile_path):
        raise HTTPException(status_code=404, detail="Artisan profile not found")
    
    try:
        with open(profile_path, "r", encoding="utf-8") as f:
            current_data = json.load(f)
        
        for key, value in update.profile.items():
            current_data[key] = value
            
        current_data["last_updated"] = time.time()
        current_data["last_editor"] = user.email or "user"
        
        with open(profile_path, "w", encoding="utf-8") as f:
            json.dump(current_data, f, indent=2)
            
        return current_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update profile: {e}")
        raise HTTPException(status_code=500, detail=f"INTERNAL_ERROR: {str(e)}")


@router.patch("/api/mission/{mission_id}/listing/draft")
async def update_listing_draft(
    mission_id: str, 
    update: DraftUpdate,
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Persist edits to the Working Listing Draft.
    """
    verify_ownership(mission_id, user)
    mission_dir = _get_mission_dir(mission_id)
    _ensure_not_locked(mission_dir)
    
    draft_path = os.path.join(mission_dir, "listing", "draft.json")
    if not os.path.exists(draft_path):
        raise HTTPException(status_code=404, detail="Listing draft not found")
        
    try:
        with open(draft_path, "r", encoding="utf-8") as f:
            current_data = json.load(f)
            
        for key, value in update.draft.items():
            current_data[key] = value
            
        current_data["last_updated"] = time.time()
        current_data["last_editor"] = user.email or "user"
        
        with open(draft_path, "w", encoding="utf-8") as f:
            json.dump(current_data, f, indent=2)
            
        return current_data
    except Exception as e:
        logger.error(f"Failed to update draft: {e}")
        raise HTTPException(status_code=500, detail=f"INTERNAL_ERROR: {str(e)}")


@router.post("/api/mission/{mission_id}/seal")
async def seal_mission(
    mission_id: str,
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Finalize the mission and seal it as CURATED_CATALOG.
    """
    try:
        # Verify ownership and get mission data
        response = supabase.table("missions").select("*").eq("id", mission_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Mission not found")
        
        mission = response.data[0]
        
        if mission["owner_id"] != user.user_id and not user.is_admin:
            raise HTTPException(status_code=403, detail="Unauthorized")
        
        # Check if already sealed
        if mission["status"] == "CURATED_CATALOG":
            return {"status": "CURATED_CATALOG", "already_sealed": True}
        
        # Check if mission is complete
        mission_status = str(mission.get("status") or "").strip().upper()
        allowed_statuses = {"COMPLETED", "SUCCESS", "PARTIAL", "WORKING_DRAFT"}
        if mission_status not in allowed_statuses:
            raise HTTPException(status_code=400, detail="INVALID_STATE: Mission not completed")
        
        # Check if result_json exists
        result_json = mission.get("result_json")
        if not result_json:
            mission_report_path = os.path.join(DATA_DIR, "missions", mission_id, "mission_report.json")
            if os.path.exists(mission_report_path):
                try:
                    with open(mission_report_path, "r", encoding="utf-8") as f:
                        result_json = json.load(f)
                except Exception as load_err:
                    logger.warning(f"Failed to load local mission report for seal fallback: {load_err}")

        if not result_json:
            raise HTTPException(status_code=400, detail="INVALID_STATE: Mission results missing")
        
        # Update status to CURATED_CATALOG
        entry_id = f"CAT_{mission_id}_{int(time.time())}"
        timestamp = time.time()
        
        # Update result_json with seal metadata
        result_json["status"] = "CURATED_CATALOG"
        result_json["catalog_entry_id"] = entry_id
        result_json["sealed_timestamp"] = timestamp
        
        # Update database
        supabase.table("missions").update({
            "status": "CURATED_CATALOG",
            "result_json": result_json
        }).eq("id", mission_id).execute()
        
        return {
            "status": "CURATED_CATALOG",
            "catalog_entry_id": entry_id,
            "sealed_timestamp": timestamp
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to seal mission {mission_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to seal mission: {str(e)}")


@router.post("/api/mission/{mission_id}/version")
async def create_new_version(
    mission_id: str,
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Create a new version of a sealed mission.
    """
    verify_ownership(mission_id, user)
    mission_dir = _get_mission_dir(mission_id)
    
    try:
        base_id = mission_id.split("_v")[0]
        parent_dir = os.path.dirname(mission_dir)
        
        existing_versions = [d for d in os.listdir(parent_dir) if d.startswith(base_id)]
        new_version_num = len(existing_versions) + 1
        new_mission_id = f"{base_id}_v{new_version_num}"
        new_mission_dir = os.path.join(parent_dir, new_mission_id)
        
        if os.path.exists(new_mission_dir):
             raise HTTPException(status_code=409, detail="Version already exists")
             
        def ignore_patterns(directory, files):
            ignore_list = []
            for f in files:
                if f in ('__pycache__', 'audio_cache', 'exports', '.tmp', 'temp'):
                    ignore_list.append(f)
                if directory.endswith('audio_outputs') and f.endswith('.mp3'):
                    ignore_list.append(f)
            return ignore_list
        
        shutil.copytree(mission_dir, new_mission_dir, ignore=ignore_patterns)
        
        # Reset Status
        new_report_path = os.path.join(new_mission_dir, "mission_report.json")
        if os.path.exists(new_report_path):
            with open(new_report_path, "r") as f:
                data = json.load(f)
            
            data["status"] = "WORKING_DRAFT"
            data["parent_mission_id"] = mission_id
            data["created_at"] = get_current_timestamp()
            data.pop("catalog_entry_id", None)
            data.pop("sealed_timestamp", None)
                
            with open(new_report_path, "w") as f:
                json.dump(data, f, indent=2)
                
        # Register new version in DB 
        # (Crucial: New version needs owner!)
        # Register new version in DB (Skipped for now due to ID constraints)
        try:
             # Logic to generate new UUID and map it to directory version is needed here.
             # For now, we rely on Filesystem source of truth for versions.
             pass
        except Exception:
             pass

        return {
            "new_mission_id": new_mission_id,
            "status": "WORKING_DRAFT",
            "parent_mission_id": mission_id
        }

    except Exception as e:
        logger.error(f"Failed to version mission: {e}")
        raise HTTPException(status_code=500, detail=f"INTERNAL_ERROR: {str(e)}")


@router.delete("/api/mission/{mission_id}")
async def delete_mission(
    mission_id: str,
    force: bool = Query(False, description="Allow deletion of sealed missions"),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """Delete a single mission."""
    # 1. Check Ownership (and DB existence) - Source of Truth
    verify_ownership(mission_id, user)
    
    # 2. Check Directory (Optional for cleanup)
    mission_dir = None
    try:
        mission_dir = _get_mission_dir(mission_id)
        if _is_locked(mission_dir) and not force:
             raise HTTPException(status_code=403, detail="MISSION_LOCKED: Use force=true to delete sealed.")
    except HTTPException as e:
        if e.status_code == 404:
            # Not found on disk, but found in DB (from Step 1) -> Safe to proceed with DB delete
            pass
        else:
            raise e

    try:
        deleted_uploads = _delete_upload_files(mission_id)
        
        # 3. Delete from filesystem if it exists
        if mission_dir and os.path.exists(mission_dir):
            shutil.rmtree(mission_dir)
            
        # 4. Delete from DB (The Clean Way)
        supabase.table("missions").delete().eq("id", mission_id).execute()

        return {
            "deleted": True,
            "mission_id": mission_id,
            "deleted_uploads": deleted_uploads,
        }
    except Exception as e:
        logger.error(f"Failed to delete mission {mission_id}: {e}")
        raise HTTPException(status_code=500, detail=f"INTERNAL_ERROR: {str(e)}")


@router.delete("/api/missions")
async def delete_all_missions(
    confirm: str = Query("", description="Safety token. Must equal DELETE_ALL"),
    include_sealed: bool = Query(False, description="Also delete sealed missions"),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Delete ALL missions for the CURRENT USER.
    """
    if confirm != "DELETE_ALL":
        raise HTTPException(status_code=400, detail="CONFIRM_REQUIRED: confirm must equal DELETE_ALL")

    # 1. Fetch User's Missions from DB
    try:
        query = supabase.table("missions").select("id").eq("owner_id", user.user_id)
        if not include_sealed:
             # How do we know if sealed in DB? "status"
             query = query.neq("status", "CURATED_CATALOG")
        
        res = query.execute()
        user_mission_ids = [row['id'] for row in res.data]
        
    except Exception as e:
        logger.error(f"Failed to fetch user missions: {e}")
        raise HTTPException(status_code=500, detail="Failed to resolve missions")

    base_dir = os.path.join(DATA_DIR, "missions")
    
    deleted_missions: List[str] = []
    skipped_missions: List[str] = []

    for m_id in user_mission_ids:
        # Validate path safety
        try:
             mission_dir = os.path.join(base_dir, m_id)
             # Basic sanity check
             if not m_id or ".." in m_id or "/" in m_id: 
                 continue
                 
             if os.path.exists(mission_dir):
                 # Double check lock if DB didn't catch it (redundant but safe)
                 if _is_locked(mission_dir) and not include_sealed:
                     skipped_missions.append(m_id)
                     continue
                     
                 _delete_upload_files(m_id)
                 shutil.rmtree(mission_dir)
                 deleted_missions.append(m_id)
             else:
                 # In DB but not on disk
                 deleted_missions.append(m_id) # Still count as "processed"
                 
        except Exception:
            skipped_missions.append(m_id)

    # 2. Batch Delete from DB
    if deleted_missions:
        supabase.table("missions").delete().in_("id", deleted_missions).execute()

    return {
        "deleted": len(deleted_missions),
        "skipped": len(skipped_missions),
        "deleted_missions": deleted_missions,
        "skipped_missions": skipped_missions,
    }


class InterviewData(BaseModel):
    interview_data: Dict[str, Any]

@router.post("/api/mission/{mission_id}/listing/generate-from-interview")
async def generate_listing_from_interview(
    mission_id: str,
    body: InterviewData,
    # user: AuthenticatedUser = Depends(get_current_user), # TEMP DISABLE AUTH
):
    """
    Generate a listing draft from interview data.
    """
    # Verify ownership
    # verify_ownership(mission_id, user) # TEMP DISABLE AUTH
    mission_dir = _get_mission_dir(mission_id)
    _ensure_not_locked(mission_dir)
    
    if not global_state.orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not ready")
    
    # Extract interview_data from Pydantic body
    interview_data = body.interview_data
        
    try:
        # LOGGING for debugging
        print(f"DEBUG: Received interview_data keys: {list(interview_data.keys())}")
        if "answers" in interview_data:
            print(f"DEBUG: First answer: {interview_data['answers'][0] if interview_data['answers'] else 'Empty'}")
        
        # Run directly as it is an async method
        result = await global_state.orchestrator.generate_listing_from_interview(
            mission_id,
            interview_data
        )
        
        # Update DB!
        # Fetch current mission to get structure
        res = supabase.table("missions").select("result_json").eq("id", mission_id).execute()
        if res.data:
            current_result = res.data[0]["result_json"] or {}
            
            # Merge listing draft
            current_result["listing_draft"] = result
            
            # Ensure marketplace_report is a dict
            if not current_result.get("marketplace_report"):
                current_result["marketplace_report"] = {}
                
            current_result["marketplace_report"]["listing_draft"] = result
            
            # Save back
            supabase.table("missions").update({
                "result_json": current_result
            }).eq("id", mission_id).execute()

        # Update local mission_report.json so frontend picks it up on reload!
        import json
        report_path = os.path.join(mission_dir, "mission_report.json")
        if os.path.exists(report_path):
            try:
                with open(report_path, "r", encoding="utf-8") as f:
                    local_report = json.load(f)
                
                if "marketplace_report" not in local_report or not isinstance(local_report["marketplace_report"], dict):
                    local_report["marketplace_report"] = {}
                
                local_report["marketplace_report"]["listing_draft"] = result
                
                with open(report_path, "w", encoding="utf-8") as f:
                    json.dump(local_report, f, indent=2)
            except Exception as e:
                logger.error(f"Failed to update local mission_report.json: {e}")

        return result
        
    except Exception as e:
        logger.error(f"Failed to generate listing from interview: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


