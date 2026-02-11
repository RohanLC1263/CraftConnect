"""
IngestAgent - Image preprocessing and validation

Validates uploaded images, extracts EXIF metadata, generates thumbnails,
and computes quality metrics. First agent in the pipeline.
"""

import logging
import hashlib
import os
import shutil
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
# Issue 28: Clean up duplicate imports
from PIL import Image, ExifTags, ImageEnhance, ImageOps

from app.agents.base_agent import BaseAgent
from app.agents.schemas import (
    ImageRecord, ExifData, QualityMetrics, DerivedImages,
    get_current_timestamp
)

logger = logging.getLogger(__name__)

# Issue 27: Use env variable for data directory
DATA_DIR = os.getenv("CRAFTCONNECT_DATA_DIR", "data")


class IngestAgent(BaseAgent):
    """
    IngestAgent - Validate and preprocess craft images.
    
    Responsibilities:
    - Validate image type/size/resolution
    - Extract EXIF metadata (camera, GPS, timestamp)
    - Create thumbnails (small/medium/large) and web-optimized version
    - Compute image quality metrics (blurriness, brightness)
    - Persist original and derivative images to storage
    
    Inputs:
        - mission_id: str
        - image_id: str
        - image_path: str (path to uploaded image)
        - uploader_id: str
    
    Outputs:
        - image_record.json artifact
        - Thumbnail images (thumb, web, roi)
    """
    
    AGENT_NAME = "IngestAgent"
    AGENT_VERSION = "v1.0"
    
    # Image constraints
    MAX_FILE_SIZE_MB = 50
    MIN_RESOLUTION = (200, 200)
    SUPPORTED_FORMATS = {"JPEG", "JPG", "PNG", "WEBP"}
    
    # Thumbnail sizes
    THUMB_SIZE = (150, 150)
    WEB_SIZE = (1200, 1200)
    
    def __init__(self, storage_base: str = "data/images", **kwargs):
        super().__init__(**kwargs)
        self.storage_base = Path(storage_base)
        self.storage_base.mkdir(parents=True, exist_ok=True)
        self.logger.info(f"{self.AGENT_NAME} initialized with storage: {self.storage_base}")
    
    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
    
    def validate_inputs(self, inputs: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate IngestAgent inputs"""
        is_valid, error_msg = super().validate_inputs(inputs)
        if not is_valid:
            return is_valid, error_msg
        
        if "image_path" not in inputs:
            return False, "Missing required field: image_path"
        if "uploader_id" not in inputs:
            return False, "Missing required field: uploader_id"
        
        image_path = Path(inputs["image_path"])
        if not image_path.exists():
            return False, f"Image file not found: {inputs['image_path']}"
        
        return True, None
    
    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute image ingestion and preprocessing.
        
        Returns:
            {
                "image_record_uri": str,
                "original_uri": str,
                "quality_ok": bool,
                "warnings": List[str]
            }
        """
        mission_id = inputs["mission_id"]
        image_id = inputs["image_id"]
        image_path = Path(inputs["image_path"])
        uploader_id = inputs["uploader_id"]
        
        self.logger.info(f"Ingesting image: {image_path}")
        
        # Validate image
        is_valid, validation_errors = self._validate_image(image_path)
        if not is_valid:
            raise ValueError(f"Image validation failed: {'; '.join(validation_errors)}")
        
        # Load image
        img = Image.open(image_path)
        
        # Extract EXIF
        exif_data = self._extract_exif(img)
        
        # Compute quality metrics
        quality_metrics = self._compute_quality_metrics(img)
        
        # Generate derivatives
        derived_images = self._generate_derivatives(img, mission_id, image_id)

        # Standardize mission artifact location expected by API
        self._write_canonical_mission_ingest_web(mission_id, derived_images.get("web"))
        
        # Copy original to storage
        original_uri = self._store_original(image_path, mission_id, image_id)
        
        # Build image record
        image_record = {
            "run_id": hashlib.sha256(f"{mission_id}_{image_id}".encode()).hexdigest()[:16],
            "image_id": image_id,
            "uploader_id": uploader_id,
            "original_uri": str(original_uri),
            "derived": {
                "thumb_uri": str(derived_images["thumb"]),
                "web_uri": str(derived_images["web"]),
                "roi_uris": [str(p) for p in derived_images.get("roi", [])]
            },
            "exif": exif_data,
            "quality": quality_metrics,
            "created_at": get_current_timestamp(),
            "agent_version": self.AGENT_VERSION
        }
        
        # Save artifact
        image_record_path = self.create_artifact(
            mission_id=mission_id,
            artifact_name="image_record.json",
            data=image_record,
            validate=True
        )
        
        quality_ok = quality_metrics["blur_score"] < 0.5 and len(quality_metrics["warnings"]) == 0
        
        return {
            "image_record_uri": str(image_record_path),
            "original_uri": str(original_uri),
            "quality_ok": quality_ok,
            "warnings": quality_metrics["warnings"]
        }
    
    def _validate_image(self, image_path: Path) -> Tuple[bool, list]:
        """Validate image format, size, and resolution"""
        errors = []
        
        # Check file size
        file_size_mb = image_path.stat().st_size / (1024 * 1024)
        if file_size_mb > self.MAX_FILE_SIZE_MB:
            errors.append(f"File size ({file_size_mb:.1f}MB) exceeds maximum ({self.MAX_FILE_SIZE_MB}MB)")
        
        # Check format
        try:
            img = Image.open(image_path)
            if img.format.upper() not in self.SUPPORTED_FORMATS:
                errors.append(f"Unsupported format: {img.format}. Supported: {self.SUPPORTED_FORMATS}")
            
            # Check resolution
            width, height = img.size
            if width < self.MIN_RESOLUTION[0] or height < self.MIN_RESOLUTION[1]:
                errors.append(
                    f"Resolution ({width}x{height}) below minimum ({self.MIN_RESOLUTION[0]}x{self.MIN_RESOLUTION[1]})"
                )
            
            img.close()
        except Exception as e:
            errors.append(f"Failed to open image: {str(e)}")
        
        return len(errors) == 0, errors
    
    def _extract_exif(self, img: Image.Image) -> Optional[Dict[str, Any]]:
        """Extract EXIF metadata from image"""
        try:
            exif_data = img._getexif()
            if not exif_data:
                return None
            
            exif = {}
            for tag_id, value in exif_data.items():
                tag = ExifTags.TAGS.get(tag_id, tag_id)
                if tag == "Make":
                    exif["camera"] = str(value)
                elif tag == "DateTime":
                    exif["timestamp"] = str(value)
                elif tag == "GPSInfo":
                    # Parse GPS coordinates
                    gps_info = value
                    gps_coords = self._parse_gps(gps_info)
                    if gps_coords:
                        exif["gps"] = gps_coords
            
            return exif if exif else None
        except Exception as e:
            self.logger.warning(f"Failed to extract EXIF: {e}")
            return None

    def _parse_gps(self, gps_info: Dict[int, Any]) -> Optional[Dict[str, float]]:
        """Parse GPSInfo to decimal degrees"""
        def _convert_to_degrees(value):
            d, m, s = value
            return d + (m / 60.0) + (s / 3600.0)

        try:
            # GPSLatitude, GPSLatitudeRef, GPSLongitude, GPSLongitudeRef
            lat_raw = gps_info.get(2)
            lat_ref = gps_info.get(1)
            lon_raw = gps_info.get(4)
            lon_ref = gps_info.get(3)

            if not all([lat_raw, lat_ref, lon_raw, lon_ref]):
                return None

            lat = _convert_to_degrees(lat_raw)
            if lat_ref != "N":
                lat = -lat

            lon = _convert_to_degrees(lon_raw)
            if lon_ref != "E":
                lon = -lon

            return {"lat": round(lat, 6), "lon": round(lon, 6)}
        except Exception:
            return None
    
    def _compute_quality_metrics(self, img: Image.Image) -> Dict[str, Any]:
        """Compute image quality metrics with scipy fallback (Issue 26)"""
        warnings = []
        
        # Convert to grayscale for analysis
        gray = img.convert("L")
        
        # Issue 26: Try scipy, fallback to PIL-only heuristics
        try:
            import numpy as np
            from scipy import ndimage
            
            img_array = np.array(gray)
            
            # Blur score (Laplacian variance)
            laplacian_var = ndimage.laplace(img_array).var()
            blur_score = 1.0 / (1.0 + laplacian_var / 100.0)
            
            # Brightness (mean pixel value)
            brightness = img_array.mean() / 255.0
            
        except ImportError:
            # Fallback: PIL-only blur/brightness estimation
            logger.warning("scipy/numpy not available, using PIL-only metrics")
            
            # Simple brightness: average of histogram
            histogram = gray.histogram()
            total_pixels = sum(histogram)
            weighted_sum = sum(i * histogram[i] for i in range(256))
            brightness = (weighted_sum / total_pixels) / 255.0 if total_pixels > 0 else 0.5
            
            # Simple blur heuristic: edge detection via ImageFilter
            from PIL import ImageFilter
            edges = gray.filter(ImageFilter.FIND_EDGES)
            edge_hist = edges.histogram()
            edge_intensity = sum(i * edge_hist[i] for i in range(256)) / sum(edge_hist) if sum(edge_hist) > 0 else 0
            # Higher edge intensity = sharper image = lower blur score
            blur_score = 1.0 / (1.0 + edge_intensity / 50.0)
        
        if blur_score > 0.5:
            warnings.append("Image appears blurry")
        
        if brightness < 0.3:
            warnings.append("Image is too dark")
        elif brightness > 0.85:
            warnings.append("Image is overexposed")
        
        return {
            "blur_score": float(blur_score),
            "brightness": float(brightness),
            "warnings": warnings
        }
    
    def _enhance_image(self, img: Image.Image) -> Image.Image:
        """
        Apply web-optimization enhancements:
        - Auto Contrast (maximize dynamic range)
        - Sharpness boost (bring out texture)
        - Color Vibrance (subtle saturation boost)
        """
        # 1. Auto Contrast (fixes 'washed out' images)
        # Convert to RGB to ensure compatibility
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        enhanced = ImageOps.autocontrast(img, cutoff=0.5)  # cutoff ignores top/bottom 0.5% outliers
        
        # 2. Sharpening (mild)
        enhancer = ImageEnhance.Sharpness(enhanced)
        enhanced = enhancer.enhance(1.6)  # 60% sharpness boost
        
        # 3. Vibrance/Color (mild)
        enhancer = ImageEnhance.Color(enhanced)
        enhanced = enhancer.enhance(1.2)  # 20% saturation boost
        
        return enhanced

    def _generate_derivatives(
        self,
        img: Image.Image,
        mission_id: str,
        image_id: str
    ) -> Dict[str, Path]:
        """Generate enhanced thumbnail and web-optimized versions"""
        derivatives = {}
        
        # Create Enhanced Version for Web/display
        try:
            enhanced_img = self._enhance_image(img)
        except Exception as e:
            self.logger.warning(f"Image enhancement failed, using original: {e}")
            enhanced_img = img.copy()

        # Thumbnail (from enhanced)
        thumb = enhanced_img.copy()
        thumb.thumbnail(self.THUMB_SIZE, Image.Resampling.LANCZOS)
        thumb_path = self.storage_base / mission_id / f"{image_id}_thumb.jpg"
        thumb_path.parent.mkdir(parents=True, exist_ok=True)
        thumb.save(thumb_path, "JPEG", quality=85)
        derivatives["thumb"] = thumb_path
        
        # Web version (from enhanced)
        web = enhanced_img.copy()
        web.thumbnail(self.WEB_SIZE, Image.Resampling.LANCZOS)
        web_path = self.storage_base / mission_id / f"{image_id}_web.jpg"
        web.save(web_path, "JPEG", quality=90, optimize=True)
        derivatives["web"] = web_path
        
        return derivatives

    def _write_canonical_mission_ingest_web(self, mission_id: str, web_path: Optional[Path]) -> None:
        """Ensure API-expected thumbnail path exists: {DATA_DIR}/missions/{mission_id}/ingest/web_optimized.jpg"""
        if not web_path:
            return

        try:
            # Issue 27: Use DATA_DIR instead of hardcoded "data"
            canonical_path = Path(DATA_DIR) / "missions" / mission_id / "ingest" / "web_optimized.jpg"
            canonical_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(web_path, canonical_path)
        except Exception as e:
            self.logger.warning(f"Failed to write canonical ingest web image: {e}")
    
    def _store_original(
        self,
        image_path: Path,
        mission_id: str,
        image_id: str
    ) -> Path:
        """Copy original image to storage"""
        import shutil
        
        original_path = self.storage_base / mission_id / f"{image_id}_original{image_path.suffix}"
        original_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image_path, original_path)
        
        return original_path
