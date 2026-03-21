import logging
import os
import math
from typing import List, Dict, Any, Tuple
from PIL import Image
from app.schemas.image_quality import ImageQualityReport, ImageCheckResult

# CONSTANTS for Heuristics
MIN_RESOLUTION_PX = 1000
MIN_COUNT_AMAZON = 3
MIN_COUNT_FLIPKART = 2

# NON-AI BOUNDARIES
NON_AI_IMAGE_JUDGMENTS = [
    "beauty",
    "artistic quality",
    "market appeal",
    "pricing suitability"
]

class ImageQualityAgent:
    """
    Deterministic linting engine for product images provided by artisans.
    No aesthetic judgments. Rules only.
    Hardened for explainability and actionable guidance.
    """
    
    AGENT_VERSION = "1.1.0"

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    async def analyze(self, image_paths: List[str], craft_identity: str, marketplace_targets: List[str] = ["amazon", "flipkart"]) -> ImageQualityReport:
        """Async wrapper for image quality analysis"""
        import asyncio
        return await asyncio.to_thread(self._analyze_sync, image_paths, craft_identity, marketplace_targets)

    def _analyze_sync(self, image_paths: List[str], craft_identity: str, marketplace_targets: List[str]) -> ImageQualityReport:
        self.logger.info(f"Starting Image Quality Analysis on {len(image_paths)} images")
        
        # Explicitly log safety boundary
        for criteria in NON_AI_IMAGE_JUDGMENTS:
            self.logger.info(f"Skipped evaluation of {criteria} (Non-AI zone)")

        checks: List[ImageCheckResult] = []
        positive_signals: List[str] = []
        decision_trace: Dict[str, Any] = {}

        # 1. Image Count Check (Blocking)
        count_check, count_trace = self._check_count(len(image_paths), marketplace_targets)
        checks.append(count_check)
        decision_trace["count_check"] = count_trace
        if count_check.status == "pass":
            positive_signals.append("✔ Good quantity of images provided")

        # 2. Resolution Check (Blocking)
        res_check, res_trace, is_high_res = self._check_resolution(image_paths)
        checks.append(res_check)
        decision_trace["resolution_check"] = res_trace
        if is_high_res:
            positive_signals.append("✔ Images meet high-resolution standards")

        # 3. Background Simplicity Check (Advisory)
        bg_check, bg_trace = self._check_background(image_paths)
        checks.append(bg_check)
        decision_trace["background_check"] = bg_trace
        if bg_check.status == "pass":
            positive_signals.append("✔ Backgrounds appear clean/simple")

        # 4. Diversity Check (Advisory)
        div_check, div_trace = self._check_diversity(image_paths)
        checks.append(div_check)
        decision_trace["diversity_check"] = div_trace
        
        # 5. Detail Suggestion (Recommended)
        detail_check = self._check_detail_needed(image_paths)
        checks.append(detail_check)

        # Aggregation & Recommendations
        overall_readiness, summary = self._aggregate_readiness(checks)
        role_recommendations = self._generate_image_role_recommendations(image_paths, checks)

        report = ImageQualityReport(
            overall_readiness=overall_readiness,
            summary=summary,
            checks=checks,
            image_role_recommendations=role_recommendations,
            positive_signals=positive_signals,
            decision_trace=decision_trace
        )
        
        return report

    def _check_count(self, count: int, targets: List[str]) -> Tuple[ImageCheckResult, Dict]:
        required = MAX_REQUIRED = 0
        if "amazon" in targets: MAX_REQUIRED = max(MAX_REQUIRED, MIN_COUNT_AMAZON)
        if "flipkart" in targets: MAX_REQUIRED = max(MAX_REQUIRED, MIN_COUNT_FLIPKART)
        
        target_min = MAX_REQUIRED if MAX_REQUIRED > 0 else 3
        
        status = "pass" if count >= target_min else "needs_attention"
        fix = f"Upload at least {target_min - count} more images." if status != "pass" else "Image count is sufficient."
        
        return ImageCheckResult(
            id="IMG_COUNT",
            display_name="Image Count",
            status=status,
            severity="blocking",
            rationale="Listings with fewer images get less visibility and are more likely to be rejected.",
            impact_type="visibility",
            fix_suggestion=fix,
            applicable_marketplaces=targets
        ), {"count": count, "threshold": target_min}

    def _check_resolution(self, paths: List[str]) -> Tuple[ImageCheckResult, Dict, bool]:
        """Check if at least one image meets 1000px requirement."""
        max_dim_found = 0
        failed_count = 0
        
        if not paths:
             return ImageCheckResult(
                id="IMG_RES",
                display_name="Resolution",
                status="needs_attention",
                severity="blocking",
                rationale="High resolution is required for zoom functionality, which builds buyer trust.",
                impact_type="trust",
                fix_suggestion="Upload images with at least 1000px width or height.",
                applicable_marketplaces=["amazon", "flipkart"]
            ), {"max_dim": 0}, False

        try:
            for p in paths:
                if not os.path.exists(p): continue
                with Image.open(p) as img:
                    w, h = img.size
                    max_dim = max(w, h)
                    max_dim_found = max(max_dim_found, max_dim)
                    if max_dim < MIN_RESOLUTION_PX:
                        failed_count += 1
        except Exception as e:
            self.logger.error(f"Error checking resolution: {e}")
            return ImageCheckResult(
                id="IMG_RES",
                display_name="Resolution",
                status="needs_attention",
                severity="blocking",
                rationale=f"Could not process image files: {str(e)}",
                impact_type="trust",
                fix_suggestion="Ensure valid image files.",
                applicable_marketplaces=[]
            ), {"error": str(e)}, False

        status = "pass" if max_dim_found >= MIN_RESOLUTION_PX else "needs_attention"
        
        return ImageCheckResult(
            id="IMG_RES",
            display_name="Resolution Check",
            status=status,
            severity="blocking",
            rationale="At least one dimension ≥ 1000px is required for marketplace zoom features.",
            impact_type="trust",
            fix_suggestion="Ensure your main image has at least 1000px on the longest side.",
            applicable_marketplaces=["amazon", "flipkart"]
        ), {"max_dim_found": max_dim_found, "threshold": MIN_RESOLUTION_PX}, (status == "pass")

    def _check_background(self, paths: List[str]) -> Tuple[ImageCheckResult, Dict]:
        """Entropy heuristic for background simplicity."""
        if not paths: return self._empty_advisory("Background")

        avg_entropy = 0.0
        try:
            for p in paths:
                if not os.path.exists(p): continue
                with Image.open(p) as img:
                    gray = img.convert("L")
                    hist = gray.histogram()
                    file_entropy = 0
                    total_pixels = sum(hist)
                    for count in hist:
                        if count > 0:
                            p_x = count / total_pixels
                            file_entropy -= p_x * math.log(p_x, 2)
                    avg_entropy += file_entropy
            
            avg_entropy /= len(paths)
        except Exception:
            pass
            
        is_noisy = avg_entropy > 7.5
        
        status = "needs_attention" if is_noisy else "pass"
        fix = "Try using a plain white or neutral background for the main image." if is_noisy else "Backgrounds look clean."
        
        return ImageCheckResult(
            id="IMG_BG",
            display_name="Background Check",
            status=status,
            severity="advisory", 
            rationale="Busy backgrounds distract from the product and lower conversion rates.",
            impact_type="conversion",
            fix_suggestion=fix,
            applicable_marketplaces=["amazon"]
        ), {"avg_entropy": avg_entropy, "threshold": 7.5}

    def _check_diversity(self, paths: List[str]) -> Tuple[ImageCheckResult, Dict]:
        """Histogram correlation to detect duplicate shots."""
        if len(paths) < 2:
            return ImageCheckResult(
                id="IMG_DIV",
                display_name="Angle Diversity",
                status="recommended",
                severity="advisory",
                rationale="Multiple distinct angles help buyers visualize the product.",
                impact_type="conversion",
                fix_suggestion="Add a side or back view.",
                applicable_marketplaces=[]
            ), {"trace": "not_enough_images"}

        duplicates_found = False
        try:
            with Image.open(paths[0]) as main_img:
                h1 = main_img.convert("RGB").histogram()
            
            for p in paths[1:]:
                with Image.open(p) as other_img:
                    h2 = other_img.convert("RGB").histogram()
                    diff_sum = sum(abs(a - b) for a, b in zip(h1, h2))
                    total_px = sum(h1) + sum(h2) 
                    similarity = 1.0 - (diff_sum / total_px) 
                    
                    if similarity > 0.95: 
                        duplicates_found = True
                        break
        except Exception:
            pass

        return ImageCheckResult(
            id="IMG_DIV",
            display_name="Angle Diversity",
            status="needs_attention" if duplicates_found else "pass",
            severity="advisory",
            rationale="Identical images waste slots. Distinct angles increase buyer confidence.",
            impact_type="conversion",
            fix_suggestion="Add a side or angled view to improve product visibility.",
            applicable_marketplaces=["amazon", "flipkart"]
        ), {"duplicates_detected": duplicates_found}

    def _check_detail_needed(self, paths: List[str]) -> ImageCheckResult:
        """Heuristic: if < 4 images, always recommend a detail shot."""
        if len(paths) < 4:
            return ImageCheckResult(
                id="IMG_DETAIL",
                display_name="Detail Shot",
                status="recommended",
                severity="advisory",
                rationale="Buyers cannot touch the product. Close-ups build trust in texture/material quality.",
                impact_type="returns",
                fix_suggestion="Add a close-up image showing texture or craftsmanship.",
                applicable_marketplaces=["amazon", "etsy"]
            )
        return ImageCheckResult(
            id="IMG_DETAIL",
            display_name="Detail Shot",
            status="pass",
            severity="advisory",
            rationale="Good variety of shots detected.",
            impact_type="returns",
            fix_suggestion="No action needed.",
            applicable_marketplaces=[]
        )

    def _aggregate_readiness(self, checks: List[ImageCheckResult]) -> Tuple[str, str]:
        blocking_fails = [c for c in checks if c.severity == "blocking" and c.status != "pass"]
        advisory_fails = [c for c in checks if c.severity == "advisory" and c.status == "needs_attention"]
        
        if blocking_fails:
            return "needs_improvement", "Critical requirements missing. Please address blocking issues."
        elif advisory_fails:
            return "almost_ready", "Good quality, but minor improvements recommended for better sales."
        else:
            return "ready", "Excellent! Your product images are marketplace-ready."

    def _generate_image_role_recommendations(self, images: List[str], checks: List[ImageCheckResult]) -> List[str]:
        """Deterministic recommendations for NEXT images to upload."""
        recommendations = []
        
        # 1. Baseline Recommendations (Always valid for a complete listing)
        # We start with these but filter based on what we *think* they have? 
        # Actually, deterministic guidance is better if we just suggest the ideal set if gaps exist.
        
        # Check specific failures to tailor top advice
        div_fail = any(c.status != "pass" for c in checks if c.id == "IMG_DIV")
        detail_needed = any(c.status != "pass" for c in checks if c.id == "IMG_DETAIL")
        count_fail = any(c.status != "pass" for c in checks if c.id == "IMG_COUNT")
        
        if count_fail or div_fail:
             recommendations.append("Angled View (Side/Back)")
        
        if detail_needed:
             recommendations.append("Close-Up / Texture Shot (Macro)")
             
        if not recommendations and len(images) < 5:
             # Even if 'ready', more is better
             recommendations.append("Lifestyle / Context Shot")

        # Ensure we always provide at least one helpful hint if not full
        if not recommendations and len(images) < 7:
             recommendations.append("Packaging or Gift-Wrap Shot")
             
        return recommendations[:3] # Top 3

    def _empty_advisory(self, name: str) -> Tuple[ImageCheckResult, Dict]:
        return ImageCheckResult(
            id="IMG_ERR",
            display_name=name,
            status="needs_attention",
            severity="advisory",
            rationale="Could not analyze images.",
            impact_type="trust",
            fix_suggestion="Check image uploads.",
            applicable_marketplaces=[]
        ), {}
