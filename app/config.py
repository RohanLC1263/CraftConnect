"""
Global State Management for CraftConnect
Holds singleton instances to avoid circular dependencies.
"""
from typing import Optional, Any

class GlobalState:
    _instance = None
    orchestrator: Optional[Any] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GlobalState, cls).__new__(cls)
        return cls._instance

# Global Singleton access
global_state = GlobalState()
