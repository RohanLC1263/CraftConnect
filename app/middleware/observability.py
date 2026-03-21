
import time
import uuid
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.context import set_request_id, set_mission_id
from app.agents.schemas import get_current_timestamp

logger = logging.getLogger(__name__)

class ObservabilityMiddleware(BaseHTTPMiddleware):
    """
    Middleware to:
    1. Generate/Extract Request ID
    2. Set Request Context
    3. Log Request/Response execution time
    4. Handle Mission ID from headers if present
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # 1. Request ID
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token_req = set_request_id(request_id)
        
        # 2. Mission ID (Optional: propagated from client or other services)
        mission_id = request.headers.get("X-Mission-ID")
        token_mission = None
        if mission_id:
            token_mission = set_mission_id(mission_id)
            
        try:
            # Log Request Start
            logger.info(f"Request Started: {request.method} {request.url.path}")
            
            response = await call_next(request)
            
            # 3. Add Header to Response
            response.headers["X-Request-ID"] = request_id
            
            # 4. Log Duration
            process_time_ms = int((time.time() - start_time) * 1000)
            logger.info(
                f"Request Completed: {response.status_code}",
                extra={
                    "props": {
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "duration_ms": process_time_ms
                    }
                }
            )
            
            return response
            
        except Exception as e:
            process_time_ms = int((time.time() - start_time) * 1000)
            logger.error(
                f"Request Failed: {str(e)}",
                exc_info=True,
                extra={
                    "props": {
                        "method": request.method,
                        "path": request.url.path,
                        "duration_ms": process_time_ms,
                        "error": str(e)
                    }
                }
            )
            raise e
            
        finally:
            # Reset Context
            set_request_id(None) # Alternatively use reset() if we tracked tokens strictly
            if token_mission:
                set_mission_id(None)
