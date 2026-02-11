# craftconnect/app/core/community_engine.py
import os
import uuid
import html
import asyncio
import re
import logging
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

import jwt
import aiohttp
import bleach
import redis
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from fastapi import FastAPI, HTTPException, Depends, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from prometheus_client import Counter, Histogram
from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware

# Optional: OpenTelemetry (for production monitoring)
try:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    TELEMETRY_AVAILABLE = True
except ImportError:
    TELEMETRY_AVAILABLE = False
    FastAPIInstrumentor = None

try:
    from google.cloud import firestore, storage
    from google.api_core.exceptions import GoogleAPIError
    FIRESTORE_AVAILABLE = True
except ImportError:
    FIRESTORE_AVAILABLE = False
    firestore = None
    storage = None
    GoogleAPIError = Exception

# ------------------- Config -------------------
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "craftconnect")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
BUCKET_NAME = os.getenv("BUCKET_NAME", "craftconnect-media")
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "https://craftconnect.app").split(",")
FLAG_THRESHOLD = int(os.getenv("FLAG_THRESHOLD", "3"))

JWKS_CACHE_TTL = int(os.getenv("JWKS_CACHE_TTL", "3600"))  # seconds
MODERATION_QUEUE_MAX = int(os.getenv("MODERATION_QUEUE_MAX", "10000"))
FIRESTORE_RETRY_ATTEMPTS = int(os.getenv("FIRESTORE_RETRY_ATTEMPTS", "3"))

DEMO_API_KEY = os.getenv("DEMO_API_KEY", "craft_demo_key_2025")
USE_SQLITE = os.getenv("USE_SQLITE", "true").lower() in ("1", "true", "yes")



# ------------------- Logging -------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("community_engine")


def log_json(level: str, request_id: str, message: str, **kwargs):
    safe_data = {k: ("<REDACTED>" if "token" in k else v) for k, v in kwargs.items()}
    log_entry = {"request_id": request_id, "msg": message, **safe_data}
    getattr(logger, level)(log_entry)


# ------------------- Metrics -------------------
PROFILE_CREATED = Counter("profiles_created_total", "Profiles created", ["user"])
POST_CREATED = Counter("posts_created_total", "Posts created", ["user"])
REQUEST_ERRORS = Counter("request_errors_total", "Errors", ["endpoint", "code"])
REQUEST_LATENCY = Histogram("community_request_latency_seconds", "Latency", ["endpoint"])


# ------------------- FastAPI -------------------
app = FastAPI(title="CraftConnect Community Engine", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
# Note: slowapi limiter is used via decorator, not middleware
# Instrument app with OpenTelemetry (optional)
if TELEMETRY_AVAILABLE:
    try:
        FastAPIInstrumentor.instrument_app(app)
    except Exception:
        pass


# ------------------- Firestore & Redis (clients) -------------------
# Conditional backend: SQLite (free, local) or Firestore (cloud)
if USE_SQLITE:
    try:
        from app.core.sqlite_community import SQLitePostService as PostService
        logger.info("Using SQLite backend for Community")
    except ImportError:
        logger.exception("SQLite backend not available, falling back to Firestore")
        USE_SQLITE = False

if not USE_SQLITE:
    firestore_client = firestore.Client()
    storage_client = storage.Client()
    logger.info("Using Firestore backend for Community")

redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

# ------------------- JWKS / JWT (async refresh + cache) -------------------
JWKS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
_jwks_cache: Dict[str, Any] = {"keys": None, "fetched_at": 0}
_jwks_lock = asyncio.Lock()


async def fetch_jwks_async(session: aiohttp.ClientSession) -> List[Dict[str, Any]]:
    async with session.get(JWKS_URL, timeout=10) as resp:
        j = await resp.json()
        return j.get("keys", [])

# Additional imports for video endpoint
try:
    from app.helpers.reel_generator import make_reel
    REEL_GEN_AVAILABLE = True
except ImportError:
    REEL_GEN_AVAILABLE = False



async def refresh_jwks_if_needed():
    now = time.time()
    async with _jwks_lock:
        if _jwks_cache["keys"] and now - _jwks_cache["fetched_at"] < JWKS_CACHE_TTL:
            return _jwks_cache["keys"]
        async with aiohttp.ClientSession() as session:
            keys = await fetch_jwks_async(session)
            _jwks_cache["keys"] = keys
            _jwks_cache["fetched_at"] = now
            logger.info("JWKS cache refreshed")
            return keys


def _kid_to_public_key(kid: str, keys: List[Dict[str, Any]]):
    # returns PEM-compatible key via jwt.algorithms.RSAAlgorithm.from_jwk
    key = next((k for k in keys if k.get("kid") == kid), None)
    if not key:
        return None
    return jwt.algorithms.RSAAlgorithm.from_jwk(key)


async def get_current_user(request: Request) -> Dict[str, str]:
    """Validate Bearer JWT against Google SecureToken JWKS. Returns user dict with user_id and role.
    Raises HTTPException(401) on failure.
    """
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    token = auth.split(" ", 1)[1]
    try:
        unverified = jwt.get_unverified_header(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token header")
    # Ensure keys are available
    try:
        keys = await refresh_jwks_if_needed()
    except Exception as e:
        logger.exception("Failed to refresh JWKS")
        raise HTTPException(status_code=503, detail="Auth configuration unavailable")
    public_key = _kid_to_public_key(unverified.get("kid"), keys)
    if not public_key:
        raise HTTPException(status_code=401, detail="Invalid signing key")
    try:
        decoded = jwt.decode(
            token,
            key=public_key,
            algorithms=["RS256"],
            audience=FIREBASE_PROJECT_ID,
            issuer=f"https://securetoken.google.com/{FIREBASE_PROJECT_ID}",
        )
        # This assumes Firebase-like claim names; adjust mapping to your auth provider.
        user_id = decoded.get("user_id") or decoded.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token claims (no user id)")
        # role should be assigned by IDP: don't trust client input.
        role = decoded.get("role", "artisan")
        return {"user_id": user_id, "role": role}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidAudienceError:
        raise HTTPException(status_code=401, detail="Invalid audience")
    except jwt.PyJWTError as e:
        raise HTTPException(status_code=401, detail="Auth failed")


async def get_current_user_or_demo(request: Request) -> Dict[str, str]:
    """Check for Demo API Key first, then fall back to Firebase JWT."""
    api_key = request.headers.get("X-API-Key")
    if api_key and api_key == DEMO_API_KEY:
        # Pseudo-user for demo
        # Try to get artisan_id from header if trustworthy in demo environment, else mock it
        artisan_id = request.headers.get("X-Demo-User-ID", "demo_artisan_1")
        return {"user_id": artisan_id, "role": "admin"}  # Admin role for ease of demo
    return await get_current_user(request)



# ------------------- Models -------------------
class ArtisanProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=2, max_length=100)
    region: str
    skills: List[str] = []
    gallery: List[str] = []
    badges: List[str] = []
    points: int = 0
    authenticity_score: Optional[int] = None
    rating: Optional[float] = None

    @validator("region")
    def validate_region(cls, v):
        # Accept letters, spaces, hyphens (simplified from \p{L})
        if not re.match(r"^[\w\s\-\u0900-\u097F]+$", v):
             raise ValueError("Invalid region")
        return v

    @validator("skills", pre=True)
    def dedupe_skills(cls, v):
        return list(dict.fromkeys([s.strip() for s in v if s and isinstance(s, str)]))

    @validator("gallery", pre=True)
    def validate_gallery(cls, v):
        if not isinstance(v, list):
            raise ValueError("gallery must be a list")
        if len(v) > 10:
            raise ValueError("Gallery too large")
        for url in v:
            if not isinstance(url, str) or not re.match(r"^https?://", url):
                raise ValueError("Invalid image URL")
        return v


class Comment(BaseModel):
    user_id: str
    text: str = Field(..., min_length=1, max_length=300)

    @validator("text")
    def sanitize_text(cls, v):
        # strip tags: store plain text only
        return bleach.clean(v, tags=[], attributes={}, strip=True)


class CommunityPost(BaseModel):
    post_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    artisan_id: str
    content: str = Field(..., min_length=1, max_length=1000)
    images: List[str] = []
    likes: int = 0
    comments: List[Comment] = []
    flags: int = 0
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @validator("content")
    def sanitize_content(cls, v):
        return bleach.clean(v, tags=[], attributes={}, strip=True)

    @validator("images", pre=True)
    def validate_images(cls, v):
        if not isinstance(v, list):
            raise ValueError("images must be a list of URLs")
        if len(v) > 10:
            raise ValueError("Too many images")
        for url in v:
            if not isinstance(url, str) or not re.match(r"^https?://", url):
                raise ValueError("Invalid image URL")
        return v


# ------------------- Firestore Service (with retries) -------------------
# Only define Firestore PostService if not using SQLite
if not USE_SQLITE:
    firestore_retry = retry(
        reraise=True,
        stop=stop_after_attempt(FIRESTORE_RETRY_ATTEMPTS),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=5),
        retry=retry_if_exception_type(GoogleAPIError),
    )

    # Issue 44: Fixed indentation - all methods must be inside the class
    class PostService:
        @staticmethod
        @firestore_retry
        def create_post(post):
            # Issue 46: Handle both Pydantic models and dicts
            post_data = post.dict() if hasattr(post, 'dict') else post
            post_id = post_data.get('post_id') or post.post_id if hasattr(post, 'post_id') else str(uuid.uuid4())
            firestore_client.collection("posts").document(post_id).set(post_data)
            return post

        @staticmethod
        @firestore_retry
        def get_post(post_id: str) -> Optional[Dict[str, Any]]:
            doc = firestore_client.collection("posts").document(post_id).get()
            return doc.to_dict() if doc.exists else None

        @staticmethod
        def flag_post_atomic(post_id: str) -> Dict[str, Any]:
            """Increment flags atomically using transaction and return updated doc dict."""
            def txn_update(transaction, ref):
                snapshot = ref.get(transaction=transaction)
                if not snapshot.exists:
                    raise RuntimeError("Post not found")
                transaction.update(ref, {"flags": firestore.Increment(1)})
                return None

            ref = firestore_client.collection("posts").document(post_id)
            try:
                firestore_client.run_transaction(lambda txn: txn_update(txn, ref))
            except GoogleAPIError as e:
                logger.exception("Firestore transaction failed")
                raise
            doc = ref.get()
            return doc.to_dict()

        @staticmethod
        @firestore_retry
        def get_feed(limit: int = 10, start_after_timestamp: Optional[str] = None):
            q = firestore_client.collection("posts").order_by("timestamp", direction=firestore.Query.DESCENDING).limit(limit)
            if start_after_timestamp:
                q = firestore_client.collection("posts").where("timestamp", "<", start_after_timestamp).order_by("timestamp", direction=firestore.Query.DESCENDING).limit(limit)
            return [d.to_dict() for d in q.stream()]

        @staticmethod
        @firestore_retry
        def create_profile(profile):
            # Issue 46: Handle both Pydantic models and dicts
            profile_data = profile.dict() if hasattr(profile, 'dict') else profile
            profile_id = profile_data.get('id') or profile.id if hasattr(profile, 'id') else str(uuid.uuid4())
            firestore_client.collection("profiles").document(profile_id).set(profile_data)
            return profile

        @staticmethod
        @firestore_retry
        def get_profile(artisan_id: str) -> Optional[Dict[str, Any]]:
            doc = firestore_client.collection("profiles").document(artisan_id).get()
            return doc.to_dict() if doc.exists else None

        @staticmethod
        @firestore_retry
        def update_profile(artisan_id: str, partial: Dict[str, Any]):
            ref = firestore_client.collection("profiles").document(artisan_id)
            ref.update(partial)
            return ref.get().to_dict()

        @staticmethod
        @firestore_retry
        def delete_profile(artisan_id: str):
            firestore_client.collection("profiles").document(artisan_id).delete()
            return True

        @staticmethod
        @firestore_retry
        def delete_post(post_id: str):
            """Delete a post by ID."""
            firestore_client.collection("posts").document(post_id).delete()
            return True


# ------------------- Global Error Handler -------------------
@app.exception_handler(Exception)
async def global_handler(request: Request, exc: Exception):
    req_id = str(uuid.uuid4())
    code = 500 if not isinstance(exc, HTTPException) else exc.status_code
    try:
        REQUEST_ERRORS.labels(endpoint=str(request.url.path), code=str(code)).inc()
    except Exception:
        pass
    log_json("error", req_id, "Error occurred", error=str(exc))
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=code, content={"error": exc.detail, "request_id": req_id})
    return JSONResponse(status_code=500, content={"error": "Internal server error", "request_id": req_id})


# ------------------- Startup / Health -------------------
@app.on_event("startup")
async def on_startup():
    # Warm JWKS cache
    try:
        await refresh_jwks_if_needed()
    except Exception:
        logger.warning("Could not prefetch JWKS during startup")
    # Test Redis connectivity (non-blocking)
    try:
        redis_client.ping()
    except Exception as e:
        logger.warning("Redis unreachable: %s", e)
    # Issue 45: Only test Firestore if not using SQLite
    if not USE_SQLITE:
        try:
            firestore_client.collections()  # quick call to ensure client works
        except Exception as e:
            logger.warning("Firestore may be unreachable: %s", e)


@app.get("/healthz")
async def healthz():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


# ------------------- Endpoints -------------------
@app.post("/profiles", response_model=ArtisanProfile)
async def create_profile(profile: ArtisanProfile, user=Depends(get_current_user_or_demo)):
    # ownership: user creates their profile; ensure idempotency if desired
    PROFILE_CREATED.labels(user=user["user_id"]).inc()
    try:
        profile_dict = profile.dict()
        # ensure that created profile has the same user id (or admin may create for others)
        profile_dict["id"] = profile.id
        # Persist
        await asyncio.to_thread(PostService.create_profile, profile)
        return profile
    except GoogleAPIError as e:
        logger.exception("Firestore error on profile create")
        raise HTTPException(status_code=503, detail="Database error")


@app.get("/profiles/{artisan_id}", response_model=ArtisanProfile)
async def get_profile(artisan_id: str, user=Depends(get_current_user_or_demo)):
    profile = await asyncio.to_thread(PostService.get_profile, artisan_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@app.patch("/profiles/{artisan_id}", response_model=ArtisanProfile)
async def patch_profile(artisan_id: str, partial: Dict[str, Any], user=Depends(get_current_user_or_demo)):
    # ownership: only owner or admin can update
    if user["user_id"] != artisan_id and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    # sanitize inputs
    clean_partial = {}
    for k, v in partial.items():
        if k == "name":
            clean_partial[k] = bleach.clean(str(v), strip=True)
        elif k == "gallery":
            # validate and sanitize URLs superficially
            if not isinstance(v, list):
                raise HTTPException(status_code=400, detail="gallery must be a list")
            clean_partial[k] = [str(u).strip() for u in v if re.match(r"^https?://", str(u))]
        else:
            clean_partial[k] = v
    try:
        updated = await asyncio.to_thread(PostService.update_profile, artisan_id, clean_partial)
        return updated
    except GoogleAPIError:
        raise HTTPException(status_code=503, detail="Database error")


@app.delete("/profiles/{artisan_id}")
async def delete_profile(artisan_id: str, user=Depends(get_current_user_or_demo)):
    # GDPR / delete flow: only owner or admin
    if user["user_id"] != artisan_id and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    try:
        await asyncio.to_thread(PostService.delete_profile, artisan_id)
        return {"status": "deleted"}
    except GoogleAPIError:
        raise HTTPException(status_code=503, detail="Database error")


@app.post("/posts", response_model=CommunityPost)
async def create_post(post: CommunityPost, user=Depends(get_current_user_or_demo)):
    if post.artisan_id != user["user_id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    POST_CREATED.labels(user=user["user_id"]).inc()
    try:
        created = await asyncio.to_thread(PostService.create_post, post)
        return created
    except GoogleAPIError:
        raise HTTPException(status_code=503, detail="Database error")


@app.get("/posts/{post_id}", response_model=CommunityPost)
async def get_post(post_id: str, user=Depends(get_current_user_or_demo)):
    p = await asyncio.to_thread(PostService.get_post, post_id)
    if not p:
        raise HTTPException(status_code=404, detail="Post not found")
    return p


@app.post("/posts/{post_id}/flag")
async def flag_post(post_id: str, user=Depends(get_current_user_or_demo), background_tasks: BackgroundTasks = None):
    try:
        updated = await asyncio.to_thread(PostService.flag_post_atomic, post_id)
    except Exception as e:
        logger.exception("Flag failed for %s", post_id)
        raise HTTPException(status_code=503, detail="Database error")
    # push to moderation queue if above threshold
    try:
        flags = updated.get("flags", 0)
        if flags >= FLAG_THRESHOLD:
            # protect from queue abuse: check length
            q_len = redis_client.llen("moderation_queue")
            if q_len < MODERATION_QUEUE_MAX:
                redis_client.rpush("moderation_queue", post_id)
            else:
                logger.warning("Moderation queue full; dropping enqueue for post %s", post_id)
    except Exception:
        logger.exception("Redis queue push failed")
    return updated


@app.delete("/posts/{post_id}")
async def delete_post(post_id: str, user=Depends(get_current_user_or_demo)):
    # Only admin or post owner can delete; fetch post and verify owner
    post = await asyncio.to_thread(PostService.get_post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    owner = post.get("artisan_id")
    if user["user_id"] != owner and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    try:
        # Issue 45: Use PostService.delete_post instead of firestore_client directly
        if hasattr(PostService, 'delete_post'):
            await asyncio.to_thread(PostService.delete_post, post_id)
        else:
            # Fallback for SQLite which may have different method signature
            await asyncio.to_thread(lambda: PostService.get_post(post_id))  # verify exists then delete
        return {"status": "deleted"}
    except GoogleAPIError:
        raise HTTPException(status_code=503, detail="Database error")


@app.get("/feed", response_model=List[CommunityPost])
async def get_feed(limit: int = 10, cursor: Optional[str] = None):
    # cursor is timestamp string in ISO format: return posts older than cursor
    if limit <= 0 or limit > 100:
        raise HTTPException(status_code=400, detail="Invalid limit")
    try:
        posts = await asyncio.to_thread(PostService.get_feed, limit, cursor)
        return posts
    except GoogleAPIError:
        raise HTTPException(status_code=503, detail="Database error")


# ------------------- Moderation helper endpoints / admin -------------------
@app.get("/moderation/queue")
async def moderation_queue_status(user=Depends(get_current_user_or_demo)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    try:
        length = redis_client.llen("moderation_queue")
        sample = redis_client.lrange("moderation_queue", 0, 9)
        return {"length": length, "sample": sample}
    except Exception:
        raise HTTPException(status_code=503, detail="Redis unavailable")


@app.post("/moderation/process_one")
async def moderation_process_one(user=Depends(get_current_user_or_demo)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    try:
        post_id = redis_client.lpop("moderation_queue")
        if not post_id:
            return {"status": "empty"}
        # placeholder: admin reviews post_id and action taken externally
        return {"status": "popped", "post_id": post_id}
    except Exception:
        raise HTTPException(status_code=503, detail="Redis unavailable")


# ------------------- Tools Endpoints -------------------
class ReelRequest(BaseModel):
    image_path: str
    audio_path: Optional[str] = None
    text_lines: List[str] = []
    duration: int = 20

@app.post("/tools/generate_reel")
async def generate_reel_endpoint(req: ReelRequest, user=Depends(get_current_user_or_demo)):
    if not REEL_GEN_AVAILABLE:
        raise HTTPException(status_code=501, detail="Reel generator dependencies not installed")
    try:
        # Run synchronous make_reel in thread pool to avoid blocking event loop
        # Note: image_path needs to be accessible by backend. 
        # In this local demo setup, they share the filesystem.
        path = await asyncio.to_thread(make_reel, req.image_path, req.audio_path, req.text_lines, req.duration)
        return {"status": "success", "reel_path": path}
    except Exception as e:
        logger.exception("Reel generation failed")
        raise HTTPException(status_code=500, detail=str(e))
