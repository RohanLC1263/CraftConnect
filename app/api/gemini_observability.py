import logging
from typing import Optional, Dict, Any
from app.core.context import (
    get_mission_id, set_mission_id, 
    get_agent_name, set_agent_name
)

# _mission_id_var and _agent_name_var removed in favor of app.core.context

logger = logging.getLogger("gemini_diag")
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s | %(message)s"))
    logger.addHandler(_h)
logger.setLevel(logging.INFO)


class GeminiContext:
    def __init__(self, mission_id: Optional[str], agent_name: Optional[str]):
        self._mission_id = mission_id
        self._agent_name = agent_name
        self._token_mission = None
        self._token_agent = None

    def __enter__(self):
        self._token_mission = set_mission_id(self._mission_id)
        self._token_agent = set_agent_name(self._agent_name)
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._token_mission is not None:
             # Directly resetting tokens is cleaner if we had the contextvar objects exposed, 
             # but helper set functions return tokens we can't easily use with 'set' 
             # without exposing the var. 
             # Actually, set_mission_id calls .set() which returns a token. 
             # But we need the var object to call .reset(token).
             # Let's import the vars from context.py (need to modify context.py to expose them or add reset methods)
             pass
        # Re-importing vars to reset tokens properly
        from app.core.context import _mission_id_ctx, _agent_name_ctx
        if self._token_mission:
            _mission_id_ctx.reset(self._token_mission)
        if self._token_agent:
            _agent_name_ctx.reset(self._token_agent)
        return False


def current_mission_id() -> Optional[str]:
    return get_mission_id()


def current_agent_name() -> Optional[str]:
    return get_agent_name()



def log_gemini_call(
    *,
    operation: str,
    model: str,
    elapsed_ms: int,
    ok: bool,
    empty: bool,
    error_type: Optional[str] = None,
    error_message: Optional[str] = None,
    candidate_count: Optional[int] = None,
    extra: Optional[Dict[str, Any]] = None,
):
    mission_id = current_mission_id()
    agent_name = current_agent_name()

    payload: Dict[str, Any] = {
        "operation": operation,
        "mission_id": mission_id,
        "agent": agent_name,
        "model": model,
        "attempt": 1,
        "elapsed_ms": elapsed_ms,
        "ok": ok,
        "empty": empty,
    }

    if candidate_count is not None:
        payload["candidates"] = candidate_count

    if not ok:
        payload["error_type"] = error_type
        payload["error_message"] = error_message

    if extra:
        payload.update({f"extra_{k}": v for k, v in extra.items()})

    if ok:
        logger.info("GEMINI_CALL %s", payload)
    else:
        logger.warning("GEMINI_CALL %s", payload)
