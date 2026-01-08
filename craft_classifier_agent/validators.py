from PIL import Image
from io import BytesIO
from typing import Dict, Any, Optional
from .exceptions import LowResolutionError, InvalidImageError

MIN_RESOLUTION = 224

def validate_image_format(image_data: bytes) -> Image.Image:
    """
    Validates that bytes can be opened as an image.
    Returns the PIL Image object for further checks.
    """
    try:
        image = Image.open(BytesIO(image_data))
        image.verify()  # Check for corruption
        
        # Re-open because verify closes the file pointer
        image = Image.open(BytesIO(image_data)) 
        return image
    except Exception as e:
        raise InvalidImageError(f"Invalid or corrupt image data: {str(e)}")

def validate_image_resolution(image: Image.Image) -> None:
    """
    Enforces minimum resolution contract (>= 224px).
    """
    width, height = image.size
    if min(width, height) < MIN_RESOLUTION:
        raise LowResolutionError(
            f"Image resolution {width}x{height} is below minimum {MIN_RESOLUTION}px."
        )

def validate_user_hints(user_hints: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Sanitizes user hints.
    """
    if user_hints is None:
        return {}
    
    # Whitelist allowed keys if needed, or just pass through for now
    # Contract says: expected_region, surface_type, is_black_and_white
    valid_keys = {"expected_region", "surface_type", "is_black_and_white"}
    return {k: v for k, v in user_hints.items() if k in valid_keys}
