import os
import shutil
import uuid
import json
import asyncio
import time
import logging
from pathlib import Path
from typing import List, Optional, Any
try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*_args, **_kwargs):
        """Fallback when python-dotenv is unavailable."""
        return False

# Load environment variables FIRST, before any other imports
load_dotenv()

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Request, status, Depends
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

# Observability Configuration
from app.core.logging_utils import configure_logging
from app.middleware.observability import ObservabilityMiddleware

# Define Logger (Configured in lifespan or immediately)
# Configure JSON logging immediately
configure_logging()
logger = logging.getLogger(__name__)

from app.api.gemini_observability import log_gemini_call
from app.core.gemini_config import validate_gemini_config

# Agents are now lazy-loaded in lifespan to prevent import blocking
# NO top-level agent imports allowed here
from app.agents.schemas import get_current_timestamp
from app.utils.system_checks import check_disk_space, validate_data_dir
from app.api.health import router as health_router
from app.config import global_state
from app.core.auth import get_current_user, get_optional_user, AuthenticatedUser
from app.routers import auth as auth_router
from app.services import mission_service
from app.core.supabase import supabase
from pydantic import BaseModel
from fastapi import Form

# --- Helper ---
def get_orchestrator():
    if global_state.orchestrator is None:
        raise HTTPException(status_code=503, detail="System not ready")
    return global_state.orchestrator

# --- Startup & Lifespan (P0-8 Fix) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate DATA_DIR
    is_valid, msg = validate_data_dir(DATA_DIR)
    if not is_valid:
        logging.error(f"DATA_DIR validation failed: {msg}")
        raise RuntimeError(msg)
    logging.info(msg)

    # Ensure interview SQLite schema exists in the active data directory.
    from app.database.interview_db import init_database as init_interview_database
    init_interview_database()

    # Validate Gemini config
    try:
        validate_gemini_config()
    except Exception as e:
        logging.warning(f"Gemini config validation failed (diagnostics may not work): {e}")

    # Initialize orchestrator
    try:
        logging.info("Initializing Agent System...")

        # Lazy Import Agents HERE to prevent top-level blocking
        from app.agents.mission_orchestrator import MissionOrchestratorAgent
        from craft_classifier_agent.agent import CraftClassifierAgent
        from app.agents.rag_retriever_agent import RAGRetrieverAgent
        from app.agents.story_generation_agent import StoryGenerationAgent
        from app.agents.packager_agent import PackagerAgent
        from app.agents.auth_validator_agent import AuthValidatorAgent
        from app.agents.image_quality_agent import ImageQualityAgent
        from app.agents.artisan_trust_profile_agent import ArtisanTrustProfileAgent
        from app.agents.listing_content_assistant import ListingContentAssistant
        from app.agents.marketplace_readiness_agent import MarketplaceReadinessAgent
        from app.agents.market_agent import MarketIntelligenceAgent
        from app.agents.visual_grounding_agent import VisualGroundingAgent

        # 1. Instantiate Core Agents
        classifier = CraftClassifierAgent()
        rag = RAGRetrieverAgent()
        story = StoryGenerationAgent()

        packager = PackagerAgent()
        auth = AuthValidatorAgent()

        # 2. Instantiate Optional/New Agents
        agent_logger = logging.getLogger("agent_init")

        img_qual = ImageQualityAgent(logger=agent_logger)
        trust = ArtisanTrustProfileAgent(logger=agent_logger)
        listing = ListingContentAssistant(logger=agent_logger)
        readiness = MarketplaceReadinessAgent(logger=agent_logger)
        market = MarketIntelligenceAgent()
        visual_grounding = VisualGroundingAgent()

        # 3. Inject into Orchestrator
        orchestrator_instance = MissionOrchestratorAgent(
            classifier_agent=classifier,
            rag_agent=rag,
            story_agent=story,
            packager_agent=packager,
            auth_validator_agent=auth,
            image_quality_agent=img_qual,
            artisan_trust_agent=trust,
            listing_assistant=listing,
            marketplace_agent=readiness,
            market_agent=market,
            visual_grounding_agent=visual_grounding
        )

        global_state.orchestrator = orchestrator_instance
        logging.info("MissionOrchestratorAgent initialized successfully")
    except Exception as e:
        import traceback

        logging.error(f"CRITICAL: Failed to initialize MissionOrchestratorAgent: {e}")
        logging.error(traceback.format_exc())
        allow_degraded = os.getenv("ALLOW_DEGRADED_STARTUP", "false").strip().lower() in {"1", "true", "yes"}
        if not allow_degraded:
            raise RuntimeError(
                "MissionOrchestratorAgent initialization failed. "
                "Set ALLOW_DEGRADED_STARTUP=true only for emergency diagnostics."
            ) from e

    yield

    # Cleanup (if any)
    logging.info("Shutting down Agent System...")

app = FastAPI(title="CraftConnect API", lifespan=lifespan)

# Include health check router
app.include_router(health_router)

# Include Auth Router (P0-2)
app.include_router(auth_router.router)

# Include Studio Read Router (Optimized)
from app.routers import studio_read
app.include_router(studio_read.router)

# Include Studio Write Router (Phase 7)
from app.routers import studio_write
app.include_router(studio_write.router)

# Include Conversation Router (Phase 2)
from app.routers import conversation
app.include_router(conversation.router)

# Include Explanation Router (Phase 3.3)
from app.routers import explanation
app.include_router(explanation.router)

# Include Interview Router (Phase 3: Voice Interview)
from app.routers import interview
app.include_router(interview.router)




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

# Add Observability Middleware
app.add_middleware(ObservabilityMiddleware)

# Data directory - Configurable
DATA_DIR = os.getenv("CRAFTCONNECT_DATA_DIR", "data")

# --- Endpoints ---

# --- P4: Secured Endpoints ---

class MissionResponse(BaseModel):
    mission_id: str
    status: str
    message: str

@app.post("/api/mission", response_model=MissionResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_mission(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user_hints: str = Form(None),
    user: AuthenticatedUser = Depends(get_current_user), 
    orchestrator_agent: Any = Depends(get_orchestrator) # Type: Any to avoid import
):
    """
    Start a new analysis mission.
    - Validates file
    - Creates DB Record (Pending)
    - Offloads processing to Background Task
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename missing")
    

    safe_filename = Path(file.filename).name
    if not safe_filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    # Create DB Record (Sync)
    try:
        mission_id = await mission_service.create_mission_record(user.user_id, f"Analysis of {safe_filename}")
    except Exception as e:
        logger.exception(f"CRITICAL: Failed to create mission record")
        raise HTTPException(status_code=500, detail="Database error while creating mission")

    # Save Upload to Temp (Sync read for safety)
    try:
        temp_dir = Path("data/temp") / mission_id
        temp_dir.mkdir(parents=True, exist_ok=True)
        local_path = temp_dir / safe_filename
        
        with open(local_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
    except Exception as e:
        logger.exception(f"CRITICAL: Failed to save temp file")
        raise HTTPException(status_code=500, detail="Failed to store uploaded file")

    # Upload Input to Storage & Update DB (Sync)
    try:
        await mission_service.upload_mission_input(mission_id, user.user_id, local_path)
    except Exception as e:
        logger.exception(f"CRITICAL: Failed to upload initial image")
        # Note: We could cleanup here, but failure here means 500 anyway.
        raise HTTPException(status_code=500, detail="Failed to upload mission input image")

    # Enqueue Background Task (Processing Only)
    background_tasks.add_task(
        mission_service.execute_mission,
        mission_id=mission_id,
        user_id=user.user_id,
        local_image_path=local_path,
        orchestrator=orchestrator_agent
    )

    return {
        "mission_id": mission_id,
        "status": "pending",
        "message": "Mission started successfully"
    }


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

# --- Static File Serving ---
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
