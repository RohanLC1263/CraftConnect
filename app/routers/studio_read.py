import os
import logging
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException, Depends, status
from app.core.auth import get_current_user, AuthenticatedUser
from app.core.supabase import supabase

# Pure Router - NO Heavy Imports allowed here
# ❌ No Agents
# ❌ No ML Models
# ❌ No Torch/Transformers

router = APIRouter()
logger = logging.getLogger("studio_read")
DATA_DIR = os.getenv("CRAFTCONNECT_DATA_DIR", "data")

@router.get("/api/missions")
async def list_missions(user: AuthenticatedUser = Depends(get_current_user)):
    """
    List missions for current user from DB.
    Optimized for speed: NO blocking calls, NO agent loading.
    """
    print(">>> ENTER /api/missions") # Instrumentation
    try:
        # P0-Audit: Backend uses Service Role (Global Client), bypassing RLS.
        # Strict user scoping applied manually below.
        query = supabase.table("missions").select("id, title, status, created_at, input_image_url")
        
        if not user.is_admin:
            query = query.eq("owner_id", user.user_id)
        
        # Execute query
        result = query.order("created_at", desc=True).execute()
        
        # Handle empty
        data = result.data if result.data else []
        
        missions = []
        for m in data:
            missions.append({
                "mission_id": m.get("id"),
                "created_at": m.get("created_at"),
                "status": m.get("status"),
                "thumbnail": m.get("input_image_url"),
                "title": m.get("title", "Untitled")
            })
            
        print(">>> EXIT /api/missions")
        return missions

    except Exception as e:
        logger.error(f"List missions failed for user {user.user_id}: {e}")
        # Fail gracefully
        print(f">>> ERROR /api/missions: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch missions: {str(e)}")

@router.get("/api/mission/{mission_id}/status")
async def get_mission_status(mission_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    """Get mission status from DB (Fast Check)"""
    try:
        response = supabase.table("missions").select("status, result_json, owner_id, input_image_url").eq("id", mission_id).execute()
        if not response.data:
            return {"global_status": "PENDING", "agents": [], "input_image_url": None, "result_json": None}
            
        mission = response.data[0]
        
        if mission["owner_id"] != user.user_id and not user.is_admin:
            raise HTTPException(status_code=403, detail="Unauthorized")
            
        status = mission["status"].upper() # PENDING, PROCESSING, COMPLETED
        
        agents = []
        result_json = mission.get("result_json")
        if status == "COMPLETED" and result_json:
            audit = result_json.get("audit_trail", {})
            for step in audit.get("steps_completed", []):
                agents.append({"agent_name": step, "status": "SUCCESS"})
        
        return {
            "global_status": status,
            "status": status, # Legacy compat
            "agents": agents,
            "input_image_url": mission.get("input_image_url"),
            "result_json": result_json  # Include full result for frontend
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        raise HTTPException(status_code=500, detail="Status check failed")

@router.get("/api/mission/{mission_id}/report")
async def get_mission_report(mission_id: str):
    """
    Read Report Manifest.
    Pure filesystem / JSON read. No heavy imports.
    """
    base_url = f"/data/missions/{mission_id}"
    mission_dir = os.path.join(DATA_DIR, "missions", mission_id)
    
    # 1. Dynamic Bundle Finder
    packager_dir = os.path.join(mission_dir, "packager")
    bundle_path = None
    if os.path.exists(packager_dir):
        try:
            for f in os.listdir(packager_dir):
                if f.endswith(".zip"):
                    bundle_path = f"{base_url}/packager/{f}"
                    break
        except Exception:
            pass
    
    # 2. Image Fallback
    img_path = f"{base_url}/artifacts/input_image.jpg"
    # Verification logic if needed, but keeping it simple for speed
    
    # 3. Report JSON
    report_data = {}
    report_path = os.path.join(mission_dir, "mission_report.json")
    if os.path.exists(report_path):
        try:
            with open(report_path, "r") as f:
                report_data = json.load(f)
        except Exception:
            pass

    return {
        "mission_id": mission_id,
        "bundle_url": bundle_path,
        "input_image": img_path,
        "report": report_data
    }
