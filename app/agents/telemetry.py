"""
Telemetry tracking for CraftConnect agents

Tracks tokens, API calls, costs, and performance metrics.
Uses Thread-Safe Logging (NDJSON format).
"""

import logging
import json
import os
from typing import Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler

logger = logging.getLogger(__name__)

# Specialized logger for telemetry events
telemetry_logger = logging.getLogger("craftconnect_telemetry")
telemetry_logger.setLevel(logging.INFO)
telemetry_logger.propagate = False  # Don't bubble up to root logger

class TelemetryTracker:
    """
    Track agent telemetry for cost estimation and monitoring.
    
    Metrics tracked:
    - Tokens used (input/output)
    - API calls made
    - Estimated costs
    - Run times
    - Success/failure rates
    
    Implementation:
    - Uses 'logging.handlers.TimedRotatingFileHandler' for thread-safe writes.
    - format: One JSON object per line (NDJSON).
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
        
        # Configure Rotating File Handler
        # Rotates at midnight every day
        log_file = self.storage_path / "telemetry_events.jsonl"
        
        # Ensure we don't add multiple handlers on re-init
        if not telemetry_logger.handlers:
            handler = TimedRotatingFileHandler(
                filename=str(log_file),
                when="midnight",
                interval=1,
                backupCount=30, # Keep 30 days
                encoding="utf-8"
            )
            # Use a formatter that just outputs the message (which will be JSON)
            formatter = logging.Formatter("%(message)s")
            handler.setFormatter(formatter)
            telemetry_logger.addHandler(handler)
            
        logger.info(f"TelemetryTracker initialized: {self.storage_path}")
    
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
        """Track a single agent run (Thread-Safe)"""
        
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
        
        # Log as JSON line
        try:
            telemetry_logger.info(json.dumps(entry, ensure_ascii=False))
        except Exception as e:
            logger.error(f"Failed to write telemetry: {e}")
        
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
    
    # NOTE: Read methods are now potentially expensive (scanning lines).
    # In production, you'd ingest these logs into ELK/Datadog.
    # We keep a basic scan for the 'get_mission_stats' requirement.
    
    def get_mission_stats(self, mission_id: str) -> Dict[str, Any]:
        """
        Get telemetry stats for a mission. 
        WARNING: Scans current log file. Expensive for huge logs.
        """
        entries = []
        
        # Get current log file path from handler
        current_log = None
        for h in telemetry_logger.handlers:
            if isinstance(h, TimedRotatingFileHandler):
                current_log = h.baseFilename
                break
                
        if current_log and os.path.exists(current_log):
             try:
                 with open(current_log, "r", encoding="utf-8") as f:
                     for line in f:
                         if not line.strip(): continue
                         try:
                             rec = json.loads(line)
                             if rec.get("mission_id") == mission_id:
                                 entries.append(rec)
                         except:
                             pass
             except Exception:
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
        # (Simplified implementation for Phase 7C)
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "status": "Telemetry Active (NDJSON Mode)"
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
