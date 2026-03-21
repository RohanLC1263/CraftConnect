
import logging
import json
import socket
from datetime import datetime, timezone
from typing import Any, Dict

from app.core.context import get_mission_id, get_request_id, get_agent_name

class JSONFormatter(logging.Formatter):
    """
    Formatter to output logs in JSON format for structured logging.
    Includes correlation IDs from context.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.hostname = socket.gethostname()

    def format(self, record: logging.LogRecord) -> str:
        # Standard log fields
        log_record: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
            "hostname": self.hostname
        }
        
        # Add Correlation IDs
        mission_id = get_mission_id()
        if mission_id:
            log_record["mission_id"] = mission_id
            
        request_id = get_request_id()
        if request_id:
            log_record["request_id"] = request_id
            
        agent_name = get_agent_name()
        if agent_name:
            log_record["agent_name"] = agent_name

        # Add Exceptions if present
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
            log_record["stack_trace"] = self.formatStack(record.stack_info)
            
        # Add Extra fields
        if hasattr(record, "props"):
            log_record.update(record.props)

        return json.dumps(log_record)

def configure_logging(level: str = "INFO"):
    """
    Configure the root logger to use JSONFormatter.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Remove existing handlers to avoid duplicates
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        
    # Create Console Handler with JSON Formatter
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(console_handler)
    
    # Create File Handler
    import os
    os.makedirs("logs", exist_ok=True)
    file_handler = logging.FileHandler("logs/app.log")
    file_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(file_handler)
    
    # Set levels for noisy libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    
    logging.info("JSON Logging Configured")
