
import os
import mimetypes
from pathlib import Path
from PIL import Image
from typing import Tuple, Optional

MAX_IMAGE_SIZE_MB = 10
VALID_MIME_TYPES = ['image/jpeg', 'image/png', 'image/webp']

def validate_image(image_path: str) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validate image file for processing.
    
    Checks:
    1. File existence
    2. File size limit
    3. Mime type
    4. PIL Image verification (detects corruption)
    
    Returns:
        (is_valid, error_code, error_message)
    """
    path = Path(image_path)
    
    # 1. Existence
    if not path.exists():
        return False, "IMAGE_NOT_FOUND", f"File not found: {image_path}"
    
    if not path.is_file():
        return False, "INVALID_PATH", f"Path is not a file: {image_path}"
        
    # 2. Size
    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > MAX_IMAGE_SIZE_MB:
        return False, "IMAGE_TOO_LARGE", f"Image size {size_mb:.2f}MB exceeds limit of {MAX_IMAGE_SIZE_MB}MB"
        
    # 3. Mime Type
    mime_type, _ = mimetypes.guess_type(path)
    if mime_type not in VALID_MIME_TYPES:
        return False, "INVALID_FORMAT", f"Unsupported image format: {mime_type}. Supported: {VALID_MIME_TYPES}"
        
    # 4. Integrity Check
    try:
        with Image.open(path) as img:
            img.verify() # Checks for corruption
    except Exception as e:
        return False, "IMAGE_CORRUPTED", f"Image file is corrupted or unreadable: {str(e)}"
        
    return True, None, None
