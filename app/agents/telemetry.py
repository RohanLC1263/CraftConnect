"""
Telemetry tracking for CraftConnect agents

Tracks tokens, API calls, costs, and performance metrics.
Uses local JSON storage (free solution).
"""

import logging
import json
from typing import Dict, Any, Optional
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class TelemetryTracker:
    """
    Track agent telemetry for cost estimation and monitoring.
    
    Metrics tracked:
    - Tokens used (input/output)
    - API calls made
    - Estimated costs
    - Run times
    - Success/failure rates
    """
    
    # Cost estimates (USD per 1K tokens) - Gemini Flash pricing
    COST_PER_1K_TOKENS = {
        "gemini-1.5-flash": {
            "input": 0.000075,   # $0.075 per 1M tokens
            "output": 0.0003     # $0.30 per 1M tokens
        },
        "gemini-1.5-pro": {
            "input": 0.00125,    # $1.25 per 1M tokens
            "output": 0.005      # $5.00 per 1M tokens
        }
    }
    
    def __init__(self, storage_path: str = "data/telemetry"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.daily_file = self._get_daily_file()
        logger.info(f"TelemetryTracker initialized: {self.storage_path}")
    
    def _get_daily_file(self) -> Path:
        """Get today's telemetry file"""
        today = datetime.now().strftime("%Y-%m-%d")
        return self.storage_path / f"telemetry_{today}.json"
    
    def track_agent_run(
        self,
        mission_id: str,
        agent_name: str,
        tokens_input: int = 0,
        tokens_output: int = 0,
        model_id: str = "gemini-1.5-flash",
        run_time_ms: int = 0,
        status: str = "SUCCESS",
        error_code: Optional[str] = None
    ):
        """Track a single agent run"""
        
        # Calculate cost
        cost_usd = self._calculate_cost(tokens_input, tokens_output, model_id)
        
        entry = {
            "timestamp": datetime.now().isoformat(),
            "mission_id": mission_id,
            "agent_name": agent_name,
            "tokens_input": tokens_input,
            "tokens_output": tokens_output,
            "tokens_total": tokens_input + tokens_output,
            "model_id": model_id,
            "cost_usd": cost_usd,
            "run_time_ms": run_time_ms,
            "status": status,
            "error_code": error_code
        }
        
        # Append to daily file
        self._append_entry(entry)
        
        logger.debug(
            f"Tracked {agent_name}: {tokens_input + tokens_output} tokens, "
            f"${cost_usd:.6f}, {run_time_ms}ms"
        )
    
    def _calculate_cost(
        self,
        tokens_input: int,
        tokens_output: int,
        model_id: str
    ) -> float:
        """Calculate cost in USD"""
        
        if model_id not in self.COST_PER_1K_TOKENS:
            model_id = "gemini-1.5-flash"  # Default
        
        rates = self.COST_PER_1K_TOKENS[model_id]
        
        cost_input = (tokens_input / 1000.0) * rates["input"]
        cost_output = (tokens_output / 1000.0) * rates["output"]
        
        return cost_input + cost_output
    
    def _append_entry(self, entry: Dict[str, Any]):
        """Append entry to daily file"""
        
        entries = []
        if self.daily_file.exists():
            with open(self.daily_file, "r", encoding="utf-8") as f:
                try:
                    entries = json.load(f)
                except json.JSONDecodeError:
                    entries = []
        
        entries.append(entry)
        
        with open(self.daily_file, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
    
    def get_mission_stats(self, mission_id: str) -> Dict[str, Any]:
        """Get telemetry stats for a mission"""
        
        entries = []
        if self.daily_file.exists():
            with open(self.daily_file, "r", encoding="utf-8") as f:
                try:
                    all_entries = json.load(f)
                    entries = [e for e in all_entries if e.get("mission_id") == mission_id]
                except json.JSONDecodeError:
                    pass
        
        if not entries:
            return {
                "mission_id": mission_id,
                "total_tokens": 0,
                "total_cost_usd": 0.0,
                "total_run_time_ms": 0,
                "agent_count": 0
            }
        
        total_tokens = sum(e.get("tokens_total", 0) for e in entries)
        total_cost = sum(e.get("cost_usd", 0.0) for e in entries)
        total_time = sum(e.get("run_time_ms", 0) for e in entries)
        
        return {
            "mission_id": mission_id,
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost,
            "total_run_time_ms": total_time,
            "agent_count": len(entries),
            "agents": [e["agent_name"] for e in entries]
        }
    
    def get_daily_summary(self) -> Dict[str, Any]:
        """Get today's telemetry summary"""
        
        if not self.daily_file.exists():
            return {
                "date": datetime.now().strftime("%Y-%m-%d"),
                "total_missions": 0,
                "total_tokens": 0,
                "total_cost_usd": 0.0
            }
        
        with open(self.daily_file, "r", encoding="utf-8") as f:
            try:
                entries = json.load(f)
            except json.JSONDecodeError:
                entries = []
        
        missions = set(e.get("mission_id") for e in entries)
        total_tokens = sum(e.get("tokens_total", 0) for e in entries)
        total_cost = sum(e.get("cost_usd", 0.0) for e in entries)
        
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_missions": len(missions),
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost,
            "agent_runs": len(entries)
        }


# Global instance
_telemetry_tracker: Optional[TelemetryTracker] = None


def get_telemetry_tracker() -> TelemetryTracker:
    """Get global telemetry tracker instance"""
    global _telemetry_tracker
    if _telemetry_tracker is None:
        _telemetry_tracker = TelemetryTracker()
    return _telemetry_tracker


def estimate_tokens(text: str) -> int:
    """
    Estimate token count from text.
    
    Rough estimate: 1 token ≈ 4 characters for English
    """
    return len(text) // 4
