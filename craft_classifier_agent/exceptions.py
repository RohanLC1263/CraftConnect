class CraftClassifierError(Exception):
    """Base exception for CraftClassifierAgent."""
    pass

class LowResolutionError(CraftClassifierError):
    """Raised when image resolution is below the contract threshold (224px)."""
    pass

class InvalidImageError(CraftClassifierError):
    """Raised when image format is invalid or file is corrupt."""
    pass

class OutOfDistributionError(CraftClassifierError):
    """Raised when input is strictly OOD (e.g. Mandana if detected via hints)."""
    pass
