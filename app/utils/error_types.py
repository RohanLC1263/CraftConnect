
from enum import Enum
from dataclasses import dataclass
from typing import Optional

class MissionStatus(str, Enum):
    SUCCESS = "SUCCESS" # Full pipeline completed
    PARTIAL = "PARTIAL" # Fallbacks used (RAG fail, Story template)
    FAILED = "FAILED"   # Unrecoverable error (Image invalid, Classifier crash)
    IN_PROGRESS = "IN_PROGRESS" # Pipeline running
    PENDING = "PENDING" # Created but not started
    CURATED_CATALOG = "CURATED_CATALOG" # Final state
    WORKING_DRAFT = "WORKING_DRAFT" # Draft state

class ErrorCode(str, Enum):
    # Validation
    IMAGE_NOT_FOUND = "IMAGE_NOT_FOUND"
    IMAGE_TOO_LARGE = "IMAGE_TOO_LARGE"
    IMAGE_CORRUPTED = "IMAGE_CORRUPTED"
    INVALID_FORMAT = "INVALID_FORMAT"
    
    # Execution
    CLASSIFICATION_FAILED = "CLASSIFICATION_FAILED"
    RAG_FAILED = "RAG_FAILED"
    STORY_GEN_FAILED = "STORY_GEN_FAILED"
    TIMEOUT_EXCEEDED = "TIMEOUT_EXCEEDED"
    INTERNAL_ERROR = "INTERNAL_ERROR"

@dataclass
class StructuredError:
    code: ErrorCode
    message: str
    suggested_action: str

def get_error_details(code: ErrorCode, original_error: Optional[Exception] = None) -> StructuredError:
    """Factory to get standard error details"""
    msg = str(original_error) if original_error else ""
    
    defaults = {
        ErrorCode.IMAGE_NOT_FOUND: ("Image file check failed", "Verify file path and permissions"),
        ErrorCode.IMAGE_TOO_LARGE: ("Image exceeds size limit", "Compress image to under 10MB"),
        ErrorCode.IMAGE_CORRUPTED: ("Image file corrupted", "Re-upload a valid image file"),
        ErrorCode.INVALID_FORMAT: ("Unsupported file format", "Convert to JPEG, PNG, or WebP"),
        ErrorCode.CLASSIFICATION_FAILED: (f"Classification service error: {msg}", "Retry mission or check classifier logs"),
        ErrorCode.RAG_FAILED: (f"Knowledge retrieval error: {msg}", "Checking network or vector store status"),
        ErrorCode.STORY_GEN_FAILED: (f"Story generation error: {msg}", "Check LLM connectivity"),
        ErrorCode.TIMEOUT_EXCEEDED: ("Operation timed out", "Retry with a smaller image or check system load"),
        ErrorCode.INTERNAL_ERROR: (f"System error: {msg}", "Contact support")
    }
    
    base_msg, action = defaults.get(code, ("Unknown error", "Check logs"))
    return StructuredError(code=code, message=base_msg, suggested_action=action)
