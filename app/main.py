import os
import shutil
import uuid
import json
import asyncio
import time
import logging
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from dotenv import load_dotenv

from app.api.gemini_observability import log_gemini_call

from app.core.gemini_config import validate_gemini_config

from app.agents.mission_orchestrator import MissionOrchestratorAgent
from app.agents.schemas import get_current_timestamp
from app.utils.system_checks import check_disk_space, validate_data_dir
from app.api.health import router as health_router

app = FastAPI(title="CraftConnect API")

# Include health check router
app.include_router(health_router)

# Include Studio Write Router (Phase 7)
from app.routers import studio_write
app.include_router(studio_write.router)

load_dotenv()

_bg_logger = logging.getLogger("mission_bg")
if not _bg_logger.handlers:
    _bh = logging.StreamHandler()
    _bh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
    _bg_logger.addHandler(_bh)
    try:
        os.makedirs("logs", exist_ok=True)
        _bfh = logging.FileHandler(os.path.join("logs", "mission_bg.log"), encoding="utf-8")
        _bfh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
        _bg_logger.addHandler(_bfh)
    except Exception:
        pass
_bg_logger.setLevel(logging.INFO)

# CORS - Configurable origins
allowed_origins_str = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173")
allowed_origins = [origin.strip() for origin in allowed_origins_str.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data directory - Configurable
DATA_DIR = os.getenv("CRAFTCONNECT_DATA_DIR", "data")

# Static Files for Artifacts
# Mounts the data directory so frontend can fetch images/audio
app.mount("/data", StaticFiles(directory=DATA_DIR), name="data")

# --- Agents ---
# Using MissionOrchestratorAgent (ViT + RAG + Local LLM)
# Initialized in startup to handle failures gracefully
orchestrator = None

# --- Startup ---
@app.on_event("startup")
async def startup_event():
    global orchestrator
    
    # Validate DATA_DIR
    is_valid, msg = validate_data_dir(DATA_DIR)
    if not is_valid:
        logging.error(f"DATA_DIR validation failed: {msg}")
        raise RuntimeError(msg)
    logging.info(msg)
    
    # Validate Gemini config (optional for diagnostics endpoints)
    try:
        validate_gemini_config()
    except Exception as e:
        logging.warning(f"Gemini config validation failed (diagnostics may not work): {e}")
    
    # Initialize orchestrator with error handling
    try:
        orchestrator = MissionOrchestratorAgent()
        logging.info("MissionOrchestratorAgent initialized successfully")
    except Exception as e:
        logging.error(f"CRITICAL: Failed to initialize MissionOrchestratorAgent: {e}")
        logging.error("API will start but mission endpoints will fail. Check model/ChromaDB setup.")
        # Don't crash the API - let it start for diagnostics


# --- Helper ---
def run_orchestrator_bg(mission_id: str, image_path: str, request_id: str):
    """
    Wrapper to run MissionOrchestratorAgent.run_mission() in background thread.
    FastAPI BackgroundTasks runs sync functions in a threadpool, so this is non-blocking.
    """
    global orchestrator
    
    _bg_logger.info("MISSION_BG [%s] %s", request_id, {"mission_id": mission_id, "step": "start"})
    err: Optional[str] = None
    temp_file_to_delete = image_path  # Track for cleanup
    
    try:
        # Check if orchestrator is initialized
        if orchestrator is None:
            err = "Orchestrator not initialized - check startup logs"
            _bg_logger.error("MISSION_BG [%s] %s", request_id, {"mission_id": mission_id, "step": "orchestrator_not_initialized"})
        else:
            try:
                # Call run_mission (returns MissionReport)
                report = orchestrator.run_mission(
                    mission_id=mission_id,
                    image_path=image_path,
                    user_hints=None
                )
                _bg_logger.info("MISSION_BG [%s] %s", request_id, {"mission_id": mission_id, "step": "orchestrator_returned", "status": report.status})
                
            except Exception as e:
                print(f"Background Orchestrator failed: {e}")
                err = f"{type(e).__name__}: {e}"
                _bg_logger.info("MISSION_BG [%s] %s", request_id, {"mission_id": mission_id, "step": "exception", "error": err})
    finally:
        # Cleanup temp file
        try:
            if os.path.exists(temp_file_to_delete):
                os.remove(temp_file_to_delete)
                _bg_logger.info("MISSION_BG [%s] %s", request_id, {"mission_id": mission_id, "step": "temp_file_deleted"})
        except Exception as e:
            _bg_logger.warning("MISSION_BG [%s] %s", request_id, {"mission_id": mission_id, "step": "temp_file_delete_failed", "error": str(e)})
        
        # MissionOrchestratorAgent saves its own report, but check for fallback
        audit_path = os.path.join(DATA_DIR, "missions", mission_id, "mission_report.json")
        if not os.path.exists(audit_path):
            _bg_logger.info("MISSION_BG %s", {"mission_id": mission_id, "step": "report_missing_fallback_write_start"})
            # Create minimal fallback report
            fallback_report = {
                "mission_id": mission_id,
                "image_id": "",
                "status": "FAILED",
                "created_at": get_current_timestamp(),
                "predicted_class": "UNKNOWN",
                "confidence_score": 0.0,
                "decision_type": "REJECT_UNCERTAIN",
                "error_code": "INTERNAL_ERROR",
                "error_message": err or "Unknown error",
                "audit_trail": {
                    "execution_start_time": get_current_timestamp(),
                    "execution_end_time": get_current_timestamp(),
                    "steps_completed": [],
                    "errors_encountered": [err] if err else [],
                    "agent_versions": {}
                }
            }
            try:
                os.makedirs(os.path.join(DATA_DIR, "missions", mission_id), exist_ok=True)
                with open(audit_path, "w") as f:
                    json.dump(fallback_report, f, indent=2)
                _bg_logger.info("MISSION_BG %s", {"mission_id": mission_id, "step": "report_missing_fallback_write_end"})
            except Exception:
                _bg_logger.info("MISSION_BG %s", {"mission_id": mission_id, "step": "report_missing_fallback_write_failed"})
        _bg_logger.info("MISSION_BG %s", {"mission_id": mission_id, "step": "end"})



# --- Endpoints ---

@app.post("/api/mission")
async def start_mission(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """Start a new mission. Max file size: 10MB"""
    request_id = str(uuid.uuid4())  # Generate request ID for tracing
    
    try:
        # Check disk space
        has_space, space_msg = check_disk_space(DATA_DIR, min_mb=100)
        if not has_space:
            raise HTTPException(status_code=507, detail=space_msg)
        
        # Check if orchestrator is ready
        if orchestrator is None:
            raise HTTPException(
                status_code=503,
                detail="System is starting up. Please try again in 30 seconds."
            )
        
        mission_id = f"mission_{uuid.uuid4().hex[:8]}"
        mission_dir = os.path.join(DATA_DIR, "missions", mission_id)
        os.makedirs(mission_dir, exist_ok=True)
        
        # Save temp file
        ext = Path(file.filename).suffix.lower() if file.filename else ""
        if ext == ".jpeg":
            ext = ".jpg"
        
        if ext not in {".jpg", ".png", ".webp"}:
            content_type = (file.content_type or "").lower()
            content_type_to_ext = {
                "image/jpeg": ".jpg",
                "image/jpg": ".jpg",
                "image/png": ".png",
                "image/webp": ".webp",
            }
            ext = content_type_to_ext.get(content_type, "")

        if not ext:
            raise HTTPException(
                status_code=400,
                detail="Unsupported upload type. Please upload a JPG, PNG, or WEBP image.",
            )

        temp_path = os.path.join(DATA_DIR, "uploads", f"{mission_id}{ext}")
        os.makedirs(os.path.dirname(temp_path), exist_ok=True)
        
        # Manual file size check (FastAPI doesn't enforce max_length)
        file_size = 0
        max_size = 10 * 1024 * 1024  # 10MB
        
        with open(temp_path, "wb") as buffer:
            for chunk in iter(lambda: file.file.read(8192), b""):
                file_size += len(chunk)
                if file_size > max_size:
                    # Cleanup partial file
                    buffer.close()
                    os.remove(temp_path)
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Maximum size: 10MB, uploaded: {file_size / 1024 / 1024:.1f}MB"
                    )
                buffer.write(chunk)
            
        # Queue background task with request ID
        background_tasks.add_task(run_orchestrator_bg, mission_id, temp_path, request_id)
        
        return {"mission_id": mission_id, "request_id": request_id}
    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/diagnostics/gemini/text")
async def diagnostics_gemini_text(prompt: str = "Say 'OK' and return one short sentence."):
    try:
        import google.generativeai as genai  # type: ignore
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"google.generativeai not available: {e}")

    model_name = os.getenv("GENAI_TEXT_MODEL", "gemini-flash-latest")
    start = time.time()
    try:
        m = genai.GenerativeModel(model_name)
        resp = m.generate_content(prompt)
        text = getattr(resp, "text", None)
        if text is None:
            text = str(resp)
        elapsed_ms = int((time.time() - start) * 1000)
        empty = not bool((text or "").strip())
        log_gemini_call(
            operation="diagnostic_text",
            model=model_name,
            elapsed_ms=elapsed_ms,
            ok=not empty,
            empty=empty,
        )
        return {"ok": not empty, "model": model_name, "elapsed_ms": elapsed_ms, "empty": empty, "text": text}
    except Exception as e:
        elapsed_ms = int((time.time() - start) * 1000)
        log_gemini_call(
            operation="diagnostic_text",
            model=model_name,
            elapsed_ms=elapsed_ms,
            ok=False,
            empty=True,
            error_type=type(e).__name__,
            error_message=str(e),
        )
        raise HTTPException(status_code=500, detail=f"Gemini text call failed: {type(e).__name__}: {e}")


@app.post("/api/diagnostics/gemini/vision")
async def diagnostics_gemini_vision(file: UploadFile = File(...)):
    try:
        import google.generativeai as genai  # type: ignore
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"google.generativeai not available: {e}")

    model_name = os.getenv("GENAI_VISION_MODEL", "gemini-flash-latest")
    prompt = "Describe the craft in the image in 1-2 sentences."

    content_type = (file.content_type or "").lower()
    if content_type not in {"image/jpeg", "image/jpg", "image/png", "image/webp"}:
        raise HTTPException(status_code=400, detail=f"Unsupported image content-type: {content_type}")

    image_bytes = await file.read()
    start = time.time()
    try:
        m = genai.GenerativeModel(model_name)
        contents = [prompt, {"mime_type": content_type, "data": image_bytes}]
        resp = m.generate_content(contents)

        candidate_count = None
        try:
            candidate_count = len(getattr(resp, "candidates", []) or [])
        except Exception:
            candidate_count = None

        text = getattr(resp, "text", None)
        if text is None:
            text = str(resp)

        elapsed_ms = int((time.time() - start) * 1000)
        empty = not bool((text or "").strip())
        log_gemini_call(
            operation="diagnostic_vision",
            model=model_name,
            elapsed_ms=elapsed_ms,
            ok=not empty,
            empty=empty,
            candidate_count=candidate_count,
        )
        return {
            "ok": not empty,
            "model": model_name,
            "elapsed_ms": elapsed_ms,
            "empty": empty,
            "candidates": candidate_count,
            "text": text,
        }
    except Exception as e:
        elapsed_ms = int((time.time() - start) * 1000)
        log_gemini_call(
            operation="diagnostic_vision",
            model=model_name,
            elapsed_ms=elapsed_ms,
            ok=False,
            empty=True,
            error_type=type(e).__name__,
            error_message=str(e),
        )
        raise HTTPException(status_code=500, detail=f"Gemini vision call failed: {type(e).__name__}: {e}")

@app.get("/api/mission/{mission_id}/status")
async def get_mission_status(mission_id: str):
    # MissionOrchestratorAgent saves mission_report.json
    report_path = os.path.join(DATA_DIR, "missions", mission_id, "mission_report.json")
    
    if not os.path.exists(report_path):
        # Return initial state if report not created yet
        return {
            "global_status": "PENDING", 
            "agents": []
        }
        
    try:
        with open(report_path, "r") as f:
            data = json.load(f)
        
        # Extract audit trail steps for agents list
        audit_trail = data.get("audit_trail", {})
        agents = []
        for step in audit_trail.get("steps_completed", []):
            agents.append({
                "agent_name": step,
                "status": "SUCCESS"
            })
        
        # MAP Backend 'status' to Contract 'global_status'
        return {
            "global_status": data.get("status", "IN_PROGRESS"),
            "agents": agents
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read mission report: {e}")

@app.get("/api/missions")
async def list_missions():
    missions = []
    base_dir = os.path.join(DATA_DIR, "missions")
    if not os.path.exists(base_dir):
        return []
        
    for m_id in os.listdir(base_dir):
        # MissionOrchestratorAgent uses mission_report.json
        report_path = os.path.join(base_dir, m_id, "mission_report.json")
        # Image might be in artifacts/ subdirectory
        img_path = os.path.join(base_dir, m_id, "artifacts", "input_image.jpg")
        if not os.path.exists(img_path):
            # Fallback to legacy path
            img_path = os.path.join(base_dir, m_id, "ingest", "web_optimized.jpg")
        
        status = "UNKNOWN"
        created_at = ""
        title = None
        
        if os.path.exists(report_path):
            try:
                with open(report_path, "r") as f:
                    d = json.load(f)
                    status = d.get("status", "UNKNOWN")
                    created_at = d.get("created_at", "")
            except:
                pass
        
        # Extract craft classification from vision output
        vision_path = os.path.join(base_dir, m_id, "vision", "vision_output.json")
        if os.path.exists(vision_path):
            try:
                with open(vision_path, "r") as f:
                    vision_data = json.load(f)
                    # Extract predicted class (e.g., "Madhubani", "Pottery", etc.)
                    predicted_class = vision_data.get("predicted_class") or vision_data.get("classification")
                    if predicted_class:
                        title = f"{predicted_class}"
            except:
                pass
        
        # Fallback title based on status
        if not title:
            if status in ["COMPLETED", "success"]:
                title = "Examination Record"
            else:
                title = "Pending Classification"
                
        thumb = f"/data/missions/{m_id}/artifacts/input_image.jpg" if os.path.exists(img_path) else None
        
        missions.append({
            "mission_id": m_id,
            "created_at": created_at,
            "status": status,
            "thumbnail": thumb,
            "title": title
        })
        
    # Sort by recent (optional but good)
    return missions

@app.get("/api/mission/{mission_id}/report")
async def get_mission_report(mission_id: str):
    # Standardized Manifest for Frontend
    # Frontend expects: vision, story, auth, market, social, audio, bundle, image
    # We map these to the likely locations in the data directory.
    
    base_url = f"/data/missions/{mission_id}"
    mission_dir = os.path.join(DATA_DIR, "missions", mission_id)
    
    # 1. Dynamic Bundle Finder
    packager_dir = os.path.join(mission_dir, "packager")
    bundle_path = None
    if os.path.exists(packager_dir):
        for f in os.listdir(packager_dir):
            if f.endswith(".zip"):
                bundle_path = f"{base_url}/packager/{f}"
                break
    
    # 2. Image Fallback
    img_path = f"{base_url}/artifacts/input_image.jpg"
    if not os.path.exists(os.path.join(mission_dir, "artifacts", "input_image.jpg")):
         if os.path.exists(os.path.join(mission_dir, "ingest", "web_optimized.jpg")):
             img_path = f"{base_url}/ingest/web_optimized.jpg"

    return {
        "mission_report": f"{base_url}/mission_report.json",
        "vision": f"{base_url}/vision/vision_output.json",
        "story": f"/api/mission/{mission_id}/story_composite",
        "market": f"{base_url}/market/pricing_recommendation.json", # Best guess for market
        "social": f"{base_url}/packager/export_manifest.json", # Contains social copy
        "auth": f"{base_url}/authvalidator/authenticity_report.json",
        "audio": f"{base_url}/media/narration_en.mp3",
        "bundle": bundle_path,
        "image": img_path
    }

@app.get("/api/mission/{mission_id}/story_composite")
async def get_story_composite(mission_id: str):
    """
    Constructs a standardized Story JSON object for the frontend.
    Handles legacy missions (heritage_story.md + json) and new missions (story_output.json).
    """
    mission_dir = os.path.join(DATA_DIR, "missions", mission_id)
    storygen_dir = os.path.join(mission_dir, "storygen")
    
    if not os.path.exists(storygen_dir):
        raise HTTPException(status_code=404, detail="Story not generated yet")

    # 1. Try new format first (story_output.json)
    output_json_path = os.path.join(storygen_dir, "story_output.json")
    if os.path.exists(output_json_path):
        try:
            with open(output_json_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass # Fallback to legacy
    
    # 2. Legacy Fallback: Stitch heritage_story.md + story_claims.json
    md_path = os.path.join(storygen_dir, "heritage_story.md")
    claims_path = os.path.join(storygen_dir, "story_claims.json")
    provenance_path = os.path.join(storygen_dir, "story_provenance.json")

    final_story = {
        "story_text": "",
        "citations": [],
        "confidence_level": "UNKNOWN",
        "status": "PARTIAL_LEGACY"
    }

    # Read Markdown
    if os.path.exists(md_path):
        with open(md_path, "r", encoding="utf-8") as f:
            final_story["story_text"] = f.read()

    # Read Citations from Claims or Provenance
    # Claims usually has [{"claim":..., "source":...}]
    raw_citations = []
    if os.path.exists(claims_path):
        try:
            with open(claims_path, "r", encoding="utf-8") as f:
                claims_data = json.load(f) # list of dicts
                if isinstance(claims_data, list):
                    raw_citations = claims_data
                elif isinstance(claims_data, dict) and "claims" in claims_data:
                    raw_citations = claims_data["claims"]
        except:
            pass
    
    # Format simple list of strings for frontend if it expects strings, 
    # OR keep structured if frontend expects objects.
    # HeritageStoryReader.tsx currently maps over citations and renders them.
    # It expects `string[]` in props: `citations?: string[]`
    # BUT `get_mission_report` said: `story_output.json` usually has structured citations?
    # Let's check how `HeritageStoryReader` works.
    
    # Convert raw citations to strings for compatibility
    fmt_citations = []
    for c in raw_citations:
        if isinstance(c, dict):
             # Try to format meaningful string
             source = c.get("source_id", c.get("source", "Unknown"))
             text = c.get("claim", c.get("fact", ""))
             fmt_citations.append(f"[{source}] {text}")
        elif isinstance(c, str):
            fmt_citations.append(c)
    
    final_story["citations"] = fmt_citations
    
    return final_story

# --- Static File Serving ---
# Mount /data directory for mission artifacts (images, reports, etc.)
if os.path.exists(DATA_DIR):
    app.mount("/data", StaticFiles(directory=DATA_DIR), name="data")

# --- SPA Serving (Production) ---
# Serve React Frontend from app/frontend_dist
FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "frontend_dist")

if os.path.exists(FRONTEND_DIST):
    # Mount assets folder explicitly to avoid catching api routes
    # (assuming Vite builds to /assets)
    if os.path.exists(os.path.join(FRONTEND_DIST, "assets")):
         app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    # Explicit root route for SPA
    @app.get("/")
    async def serve_root():
        index_path = os.path.join(FRONTEND_DIST, "index.html")
        if os.path.exists(index_path):
             return FileResponse(index_path)
        return JSONResponse({"status": "Frontend not generated", "hint": "Run npm run build"}, status_code=404)

    # Catch-all route for SPA
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # 1. API/Data protection (should be handled by previous routes, but safety check)
        if full_path.startswith("api/") or full_path.startswith("data/"):
             raise HTTPException(status_code=404, detail="Not found")

        # 2. Check if static file exists in dist
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        
        # 3. Fallback to index.html for SPA routing
        index_path = os.path.join(FRONTEND_DIST, "index.html")
        if os.path.exists(index_path):
             return FileResponse(index_path)
        
        raise HTTPException(status_code=404, detail="Frontend not found")

if __name__ == "__main__":
    import uvicorn
    # Production mode: host 0.0.0.0, port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
