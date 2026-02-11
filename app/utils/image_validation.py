
import os
import mimetypes
from pathlib import Path
from PIL import Image
from typing import Tuple, Optional

MAX_IMAGE_SIZE_MB = 10
VALID_MIME_TYPES = ['image/jpeg', 'image/png', 'image/webp']
# Issue 22: Decompression bomb protection (max 25 megapixels)
MAX_PIXELS = 25 * 1024 * 1024
# Valid PIL formats
VALID_PIL_FORMATS = ['JPEG', 'PNG', 'WEBP']

def validate_image(image_path: str) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validate image file for processing.
    
    Checks:
    1. File existence
    2. File size limit
    3. Content-based type detection (Issue 22)
    4. Decompression bomb protection (Issue 22)
    5. PIL Image verification (detects corruption)
    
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
    
    # 3 & 4 & 5: Content-based validation with PIL
    try:
        with Image.open(path) as img:
            # Issue 22: Content-based format detection (not extension-based)
            if img.format not in VALID_PIL_FORMATS:
                return False, "INVALID_FORMAT", f"Unsupported image format: {img.format}. Supported: {VALID_PIL_FORMATS}"
            
            # Issue 22: Decompression bomb protection
            width, height = img.size
            if width * height > MAX_PIXELS:
                return False, "IMAGE_TOO_LARGE", f"Image dimensions ({width}x{height}) exceed maximum pixel limit"
            
            # Verify integrity
            img.verify()
    except Image.DecompressionBombError:
        return False, "DECOMPRESSION_BOMB", "Image appears to be a decompression bomb and was rejected"
    except Exception as e:
        return False, "IMAGE_CORRUPTED", f"Image file is corrupted or unreadable: {str(e)}"
        
    return True, None, None
