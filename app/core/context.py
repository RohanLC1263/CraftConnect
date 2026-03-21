
import contextvars
from typing import Optional

# Context Variables
_mission_id_ctx = contextvars.ContextVar("mission_id", default=None)
_request_id_ctx = contextvars.ContextVar("request_id", default=None)
_agent_name_ctx = contextvars.ContextVar("agent_name", default=None)

# Export for low-level token management
__all__ = [
    "get_mission_id", "set_mission_id", 
    "get_request_id", "set_request_id", 
    "get_agent_name", "set_agent_name",
    "_mission_id_ctx", "_request_id_ctx", "_agent_name_ctx"
]


def get_mission_id() -> Optional[str]:
    return _mission_id_ctx.get()

def set_mission_id(mission_id: Optional[str]):
    return _mission_id_ctx.set(mission_id)

def get_request_id() -> Optional[str]:
    return _request_id_ctx.get()

def set_request_id(request_id: Optional[str]):
    return _request_id_ctx.set(request_id)

def get_agent_name() -> Optional[str]:
    return _agent_name_ctx.get()

def set_agent_name(agent_name: Optional[str]):
    return _agent_name_ctx.set(agent_name)
