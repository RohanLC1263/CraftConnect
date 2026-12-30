import os
import logging
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.responses import FileResponse
from app.core.auth import get_current_user, AuthenticatedUser
from app.core.supabase import supabase

# Pure Router - NO Heavy Imports allowed here
# ❌ No Agents
# ❌ No ML Models
# ❌ No Torch/Transformers

router = APIRouter()
logger = logging.getLogger("studio_read")
DATA_DIR = os.getenv("CRAFTCONNECT_DATA_DIR", "data")


def _get_mission_record(mission_id: str) -> Optional[Dict[str, Any]]:
    try:
        response = (
            supabase
            .table("missions")
            .select("id, status, title, input_image_url, result_json, owner_id")
            .eq("id", mission_id)
            .execute()
        )
        if response.data:
            return response.data[0]
    except Exception as e:
        logger.warning("Failed to fetch mission %s from Supabase: %s", mission_id, e)
    return None


def _check_ownership(mission: Optional[Dict[str, Any]], user: AuthenticatedUser) -> None:
    """
    Mirrors the ownership check used in get_mission_status/list_missions:
    only the mission's owner (or an admin) may access it. A mission with no
    recorded owner is admin-only. A mission of None (not found) is left to the caller.
    """
    if mission and not user.is_admin:
        owner_id = mission.get("owner_id")
        if owner_id is None or owner_id != user.user_id:
            raise HTTPException(status_code=403, detail="Unauthorized")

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
        
        # Check interview status
        interview_status = _get_interview_status_for_mission(mission_id, user.user_id)
        
        agents = []
        result_json = mission.get("result_json")
        if status == "COMPLETED" and result_json:
            audit = result_json.get("audit_trail", {})
            for step in audit.get("steps_completed", []):
                agents.append({"agent_name": step, "status": "SUCCESS"})
        
        return {
            "global_status": status,
            "status": status, # Legacy compat
            "interview_status": interview_status, # NEW
            "agents": agents,
            "input_image_url": mission.get("input_image_url"),
            "result_json": result_json  # Include full result for frontend
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        raise HTTPException(status_code=500, detail="Status check failed")

# Helper to check interview status without heavier imports
def _get_interview_status_for_mission(mission_id: str, artisan_id: str) -> str:
    """
    Check if there is a COMPLETED interview session for this artisan.
    Note: Current schema links interview to artisan_id, not mission_id explicitly.
    So we check if the artisan has a completed session created recently (or linked via answer generation).
    
    Actually, to be strict, we should check if this specific mission has data/interviews/...
    But since we are using SQLite, we can check the interview_sessions table.
    We'll assume the most recent completed session for this artisan is relevant if we don't have explicit link.
    
    TODO: Add explicit mission_id to interview_sessions table in future schema update.
    For now, we check if the artisan has ANY completed interview.
    """
    try:
        import sqlite3
        import os
        from pathlib import Path
        
        DATA_DIR = Path(os.getenv("CRAFTCONNECT_DATA_DIR", "data"))
        DB_PATH = str(DATA_DIR / "craftconnect.db")
        
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Check for completed session for this artisan
        cursor.execute("""
            SELECT status, completed_at 
            FROM interview_sessions 
            WHERE artisan_id = ? AND status = 'completed'
            ORDER BY completed_at DESC 
            LIMIT 1
        """, (artisan_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return "COMPLETED"
            
        # Check for in-progress
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT status 
            FROM interview_sessions 
            WHERE artisan_id = ? AND status = 'in_progress'
            ORDER BY created_at DESC 
            LIMIT 1
        """, (artisan_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return "IN_PROGRESS"
            
    except Exception as e:
        print(f"Interview status check failed: {e}")
        pass
        
    return "NOT_STARTED"

@router.get("/api/mission/{mission_id}/report")
async def get_mission_report(mission_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    """
    Read Report Manifest.
    Pure filesystem / JSON read. No heavy imports.
    """
    # Ownership check (mirrors get_mission_status pattern)
    mission = _get_mission_record(mission_id)
    _check_ownership(mission, user)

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

    if not report_data or not os.path.isdir(mission_dir):
        if mission:
            report_data = report_data or (mission.get("result_json") or {})
            if mission.get("input_image_url"):
                img_path = mission["input_image_url"]

    if not report_data and mission is None:
        raise HTTPException(status_code=404, detail="Mission not found")

    return {
        "mission_id": mission_id,
        "bundle_url": bundle_path,
        "input_image": img_path,
        "report": report_data
    }


@router.get("/api/mission/{mission_id}/interview/latest")
async def get_latest_interview(mission_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    """
    Get the latest completed interview session for the artisan who owns this mission,
    formatted for listing generation.
    """
    import sqlite3
    import os
    from pathlib import Path

    # Ownership check (mirrors get_mission_status pattern)
    mission = _get_mission_record(mission_id)
    _check_ownership(mission, user)

    # interview_sessions has no mission_id column (only artisan_id), so scope by
    # the mission's owner instead of the requesting user, so an admin viewing
    # another artisan's mission still gets that artisan's interview, not their own.
    owner_id = mission.get("owner_id") if mission else None
    artisan_id = owner_id or user.user_id

    DATA_DIR = Path(os.getenv("CRAFTCONNECT_DATA_DIR", "data"))
    DB_PATH = str(DATA_DIR / "craftconnect.db")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Find latest completed session belonging to this mission's artisan.
        cursor.execute("""
            SELECT session_id
            FROM interview_sessions
            WHERE status = 'completed' AND artisan_id = ?
            ORDER BY completed_at DESC
            LIMIT 1
        """, (artisan_id,))
        session = cursor.fetchone()

        if not session:
            return {"interview_data": {}}

        session_id = session[0]

        # Get answers joined with questions for category info
        cursor.execute("""
            SELECT
                q.category,
                q.order_index,
                a.english_translation,
                a.confidence_score
            FROM interview_answers a
            JOIN interview_questions q
                ON a.question_id = q.id
            WHERE a.session_id = ?
            ORDER BY q.order_index ASC
        """, (session_id,))

        answers = cursor.fetchall()

        formatted_answers = [
            {
                "question": row[0],
                "answer": row[2],
                "english": row[2],
                "confidence": row[3]
            }
            for row in answers
            if row[2]
        ]

        return {
            "interview_data": {
                "answers": formatted_answers,
                "session_id": session_id
            }
        }

    finally:
        conn.close()


@router.get("/api/mission/{mission_id}/report/pdf")
async def get_mission_report_pdf(mission_id: str, user: AuthenticatedUser = Depends(get_current_user)):
    """
    Generate and return a professional PDF report for the mission.
    Reads mission_report.json + listing/draft.json + input image,
    generates an A4 PDF, and returns it as a file download.
    """
    import tempfile

    # Ownership check (mirrors get_mission_status pattern)
    mission = _get_mission_record(mission_id)
    _check_ownership(mission, user)

    mission_dir = os.path.join(DATA_DIR, "missions", mission_id)
    mission_dir_exists = os.path.isdir(mission_dir)

    report_data = {}
    if mission_dir_exists:
        report_path = os.path.join(mission_dir, "mission_report.json")
        if os.path.exists(report_path):
            try:
                with open(report_path, "r", encoding="utf-8") as f:
                    report_data = json.load(f)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Failed to read report: {e}")

    if not report_data:
        if not mission:
            raise HTTPException(status_code=404, detail="Mission not found")
        report_data = mission.get("result_json") or {}

    if not report_data:
        raise HTTPException(status_code=404, detail="Mission report not found")

    craft_identity = report_data.get("predicted_class", "UNKNOWN")

    # Load listing draft
    listing_draft = {}
    if mission_dir_exists:
        draft_path = os.path.join(mission_dir, "listing", "draft.json")
        if os.path.exists(draft_path):
            try:
                with open(draft_path, "r", encoding="utf-8") as f:
                    listing_draft = json.load(f)
            except Exception:
                pass

    # If no draft.json, try to extract from marketplace_report in mission_report
    if not listing_draft:
        mp = report_data.get("marketplace_report", {})
        listing_draft = mp.get("listing_draft", {}) or report_data.get("listing_draft", {})

    # Find image
    image_path = None
    if mission_dir_exists:
        for candidate in [
            os.path.join(mission_dir, "ingest", "input_image.jpg"),
            os.path.join(mission_dir, "ingest", "input_image.png"),
            os.path.join(mission_dir, "artifacts", "input_image.jpg"),
        ]:
            if os.path.exists(candidate):
                image_path = candidate
                break

    # Generate PDF
    from app.services.pdf_generator import generate_artisan_report_pdf

    pdf_dir = os.path.join(mission_dir, "reports") if mission_dir_exists else os.path.join(DATA_DIR, "report_cache", mission_id)
    os.makedirs(pdf_dir, exist_ok=True)
    output_path = os.path.join(pdf_dir, "artisan_report.pdf")

    try:
        generate_artisan_report_pdf(
            mission_id=mission_id,
            image_path=image_path or "",
            craft_identity=craft_identity,
            listing_draft=listing_draft,
            output_path=output_path,
        )
    except Exception as e:
        logger.exception("PDF generation failed")
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")

    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=f"CraftConnect_Report_{mission_id[:8]}.pdf",
    )

