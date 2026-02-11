"""
QAAgent - Quality assurance and validation

Runs automated checks on all outputs: spellcheck, length validation, platform compliance,
and cultural safety. Generates QA report with pass/warn/fail status.
"""

import logging
import json
import re
from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path

from app.agents.base_agent import BaseAgent
from app.agents.schemas import QAReport, QACheck, get_current_timestamp

logger = logging.getLogger(__name__)


class QAAgent(BaseAgent):
    """
    QAAgent - Automated quality assurance.
    
    System Prompt:
    You are QAAgent. Run a deterministic suite of checks on all outputs: spelling, length 
    limits, platform formatting compliance, presence of authenticity warnings, and policy 
    checks for cultural sensitivity. If critical checks fail, set mission status to HOLD.
    
    Inputs:
        - mission_id: str
        - image_id: str
        - export_manifest_uri: str
        - authenticity_report_uri: str (optional)
    
    Outputs:
        - qa_report.json
    """
    
    AGENT_NAME = "QAAgent"
    AGENT_VERSION = "v1.0"
    
    # Issue 33: Forbidden words - FAIL severity (truly pejorative)
    FORBIDDEN_WORDS_FAIL = [
        "primitive", "backward", "savage", "exotic"
    ]
    
    # Issue 33: Contextual words - WARN severity (may be legitimate e.g., "tribal art")
    FORBIDDEN_WORDS_WARN = [
        "tribal"
    ]
    
    # Platform limits (from PackagerAgent)
    PLATFORM_LIMITS = {
        "etsy": {"title": 140, "description": 1000, "tags": 13},
        "amazon": {"title": 50, "description": 2000, "tags": 7},
        "instagram": {"caption": 2200, "hashtags": 30},
    }
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.logger.info(f"{self.AGENT_NAME} initialized")
    
    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
    
    def validate_inputs(self, inputs: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate QAAgent inputs"""
        is_valid, error_msg = super().validate_inputs(inputs)
        if not is_valid:
            return is_valid, error_msg
        
        if "export_manifest_uri" not in inputs:
            return False, "Missing required field: export_manifest_uri"
        
        # Issue 32: Verify file exists and is valid JSON
        manifest_path = Path(inputs["export_manifest_uri"])
        if not manifest_path.exists():
            return False, f"Export manifest not found: {manifest_path}"
        
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                json.load(f)
        except json.JSONDecodeError as e:
            return False, f"Export manifest is not valid JSON: {e}"
        except Exception as e:
            return False, f"Failed to read export manifest: {e}"
        
        return True, None
    
    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute QA checks.
        
        Returns:
            {
                "qa_report_uri": str,
                "overall_status": "PASS" | "WARN" | "FAIL" | "HOLD",
                "num_checks": int,
                "num_failed": int
            }
        """
        mission_id = inputs["mission_id"]
        image_id = inputs["image_id"]
        export_manifest_uri = inputs["export_manifest_uri"]
        auth_uri = inputs.get("authenticity_report_uri")
        
        # Load export manifest
        with open(export_manifest_uri, "r", encoding="utf-8") as f:
            export_manifest = json.load(f)
        
        auth_report = None
        if auth_uri:
            with open(auth_uri, "r", encoding="utf-8") as f:
                auth_report = json.load(f)
        
        self.logger.info(f"Running QA checks for image: {image_id}")
        
        # Run all checks
        checks = []
        
        # 1. Platform compliance checks
        checks.extend(self._check_platform_compliance(export_manifest))
        
        # 2. Content quality checks
        checks.extend(self._check_content_quality(export_manifest))
        
        # 3. Cultural sensitivity checks
        checks.extend(self._check_cultural_sensitivity(export_manifest))
        
        # 4. Authenticity warning check
        checks.append(self._check_authenticity_warning(export_manifest, auth_report))
        
        # 5. Completeness check
        checks.append(self._check_completeness(export_manifest))
        
        # Determine overall status
        overall_status = self._compute_overall_status(checks)
        
        # Generate remediation steps
        remediation_steps = self._generate_remediation_steps(checks)
        
        # Build QA report
        qa_report = {
            "image_id": image_id,
            "checks": checks,
            "overall_status": overall_status,
            "screenshots_uri": None,  # TODO: Stubbed - pending integration
            "remediation_steps": remediation_steps,
            "created_at": get_current_timestamp(),
            "agent_version": self.AGENT_VERSION
        }
        
        qa_report_path = self.create_artifact(
            mission_id=mission_id,
            artifact_name="qa_report.json",
            data=qa_report,
            validate=True
        )
        
        num_failed = sum(1 for c in checks if c["status"] == "FAIL")
        
        return {
            "qa_report_uri": str(qa_report_path),
            "overall_status": overall_status,
            "num_checks": len(checks),
            "num_failed": num_failed
        }
    
    def _check_platform_compliance(self, manifest: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check platform-specific constraints"""
        checks = []
        platforms = manifest.get("platforms", {})
        
        for platform, data in platforms.items():
            if platform not in self.PLATFORM_LIMITS:
                continue
            
            limits = self.PLATFORM_LIMITS[platform]
            
            # Check title length
            if "title" in data and "title" in limits:
                title_len = len(data["title"])
                if title_len > limits["title"]:
                    checks.append({
                        "check_name": f"{platform}_title_length",
                        "status": "FAIL",
                        "details": f"Title too long: {title_len}/{limits['title']} chars"
                    })
                else:
                    checks.append({
                        "check_name": f"{platform}_title_length",
                        "status": "PASS",
                        "details": f"Title length OK: {title_len}/{limits['title']} chars"
                    })
            
            # Check description length
            if "description" in data and "description" in limits:
                desc_len = len(data["description"])
                if desc_len > limits["description"]:
                    checks.append({
                        "check_name": f"{platform}_description_length",
                        "status": "FAIL",
                        "details": f"Description too long: {desc_len}/{limits['description']} chars"
                    })
                else:
                    checks.append({
                        "check_name": f"{platform}_description_length",
                        "status": "PASS",
                        "details": f"Description length OK: {desc_len}/{limits['description']} chars"
                    })
            
            # Check tag count
            if "tags" in data and "tags" in limits:
                tag_count = len(data["tags"])
                if tag_count > limits["tags"]:
                    checks.append({
                        "check_name": f"{platform}_tag_count",
                        "status": "FAIL",
                        "details": f"Too many tags: {tag_count}/{limits['tags']}"
                    })
                else:
                    checks.append({
                        "check_name": f"{platform}_tag_count",
                        "status": "PASS",
                        "details": f"Tag count OK: {tag_count}/{limits['tags']}"
                    })
        
        return checks
    
    def _check_content_quality(self, manifest: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check content quality (spelling, grammar)"""
        checks = []
        platforms = manifest.get("platforms", {})
        
        # Simple spellcheck on common words
        all_text = ""
        for platform, data in platforms.items():
            if "title" in data:
                all_text += data["title"] + " "
            if "description" in data:
                all_text += data["description"] + " "
        
        # Check for common typos
        typos_found = []
        common_typos = {
            "teh": "the",
            "recieve": "receive",
            "occured": "occurred"
        }
        
        for typo, correct in common_typos.items():
            if typo in all_text.lower():
                typos_found.append(f"{typo} -> {correct}")
        
        if typos_found:
            checks.append({
                "check_name": "spelling",
                "status": "WARN",
                "details": f"Possible typos: {', '.join(typos_found)}"
            })
        else:
            checks.append({
                "check_name": "spelling",
                "status": "PASS",
                "details": "No common typos detected"
            })
        
        return checks
    
    def _check_cultural_sensitivity(self, manifest: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check for culturally insensitive language (Issue 33: tiered severity)"""
        checks = []
        platforms = manifest.get("platforms", {})
        
        # Collect all text
        all_text = ""
        for platform, data in platforms.items():
            for key, value in data.items():
                if isinstance(value, str):
                    all_text += value.lower() + " "
        
        # Check for FAIL-severity forbidden words
        fail_words_found = []
        for word in self.FORBIDDEN_WORDS_FAIL:
            if word in all_text:
                fail_words_found.append(word)
        
        if fail_words_found:
            checks.append({
                "check_name": "cultural_sensitivity",
                "status": "FAIL",
                "details": f"Forbidden words found: {', '.join(fail_words_found)}"
            })
        else:
            # Check for WARN-severity contextual words
            warn_words_found = []
            for word in self.FORBIDDEN_WORDS_WARN:
                # Issue 33: Allow "tribal art" but flag isolated "tribal"
                if word in all_text and "tribal art" not in all_text:
                    warn_words_found.append(word)
            
            if warn_words_found:
                checks.append({
                    "check_name": "cultural_sensitivity",
                    "status": "WARN",
                    "details": f"Contextual words detected (review recommended): {', '.join(warn_words_found)}"
                })
            else:
                checks.append({
                    "check_name": "cultural_sensitivity",
                    "status": "PASS",
                    "details": "No culturally insensitive language detected"
                })
        
        return checks
    
    def _check_authenticity_warning(
        self,
        manifest: Dict[str, Any],
        auth_report: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Check if authenticity warning is present when needed"""
        
        if not auth_report:
            return {
                "check_name": "authenticity_warning",
                "status": "PASS",
                "details": "No authenticity report available"
            }
        
        requires_review = auth_report.get("requires_human_review", False)
        has_warning = manifest.get("auth_warning") is not None
        
        if requires_review and not has_warning:
            return {
                "check_name": "authenticity_warning",
                "status": "FAIL",
                "details": "Authenticity warning missing despite low score"
            }
        elif requires_review and has_warning:
            return {
                "check_name": "authenticity_warning",
                "status": "PASS",
                "details": "Authenticity warning properly included"
            }
        else:
            return {
                "check_name": "authenticity_warning",
                "status": "PASS",
                "details": "No authenticity warning needed"
            }
    
    def _check_completeness(self, manifest: Dict[str, Any]) -> Dict[str, Any]:
        """Check if all required fields are present"""
        
        platforms = manifest.get("platforms", {})
        
        if not platforms:
            return {
                "check_name": "completeness",
                "status": "FAIL",
                "details": "No platform outputs generated"
            }
        
        # Check if each platform has required fields
        incomplete = []
        for platform, data in platforms.items():
            if platform in ["etsy", "amazon"]:
                if "title" not in data or "description" not in data:
                    incomplete.append(platform)
        
        if incomplete:
            return {
                "check_name": "completeness",
                "status": "WARN",
                "details": f"Incomplete platforms: {', '.join(incomplete)}"
            }
        
        return {
            "check_name": "completeness",
            "status": "PASS",
            "details": f"All {len(platforms)} platforms have required fields"
        }
    
    def _compute_overall_status(self, checks: List[Dict[str, Any]]) -> str:
        """Compute overall QA status"""
        
        has_fail = any(c["status"] == "FAIL" for c in checks)
        has_warn = any(c["status"] == "WARN" for c in checks)
        
        # Critical failures
        critical_checks = ["cultural_sensitivity", "authenticity_warning"]
        critical_fail = any(
            c["check_name"] in critical_checks and c["status"] == "FAIL"
            for c in checks
        )
        
        if critical_fail:
            return "HOLD"
        elif has_fail:
            return "FAIL"
        elif has_warn:
            return "WARN"
        else:
            return "PASS"
    
    def _generate_remediation_steps(self, checks: List[Dict[str, Any]]) -> List[str]:
        """Generate remediation steps for failed checks"""
        steps = []
        
        for check in checks:
            if check["status"] in ["FAIL", "WARN"]:
                check_name = check["check_name"]
                
                if "length" in check_name:
                    steps.append(f"Shorten {check_name.replace('_', ' ')} to meet platform limits")
                elif "tag_count" in check_name:
                    steps.append(f"Reduce number of tags for {check_name.split('_')[0]}")
                elif check_name == "cultural_sensitivity":
                    steps.append("Remove culturally insensitive language and regenerate content")
                elif check_name == "authenticity_warning":
                    steps.append("Add authenticity warning to all platform outputs")
                elif check_name == "spelling":
                    steps.append("Review and fix spelling errors")
                elif check_name == "completeness":
                    steps.append("Complete missing platform fields")
        
        return steps
