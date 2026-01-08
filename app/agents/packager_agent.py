"""
PackagerAgent - Platform-ready content packaging

Creates formatted exports for multiple platforms (Amazon, Etsy, Instagram, WhatsApp)
with platform-specific constraints and SEO optimization.
"""

import logging
import json
from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import tempfile

from app.agents.base_agent import BaseAgent
from app.agents.schemas import ExportManifest, PlatformOutput, get_current_timestamp

logger = logging.getLogger(__name__)


class PackagerAgent(BaseAgent):
    """
    PackagerAgent - Create platform-ready exports.
    
    System Prompt:
    You are PackagerAgent. Create platform-specific formatted outputs (titles, descriptions, 
    tags) using the heritage_story and pricing_recommendation artifacts. Follow platform 
    length constraints and SEO best practices.
    
    Inputs:
        - mission_id: str
        - image_id: str
        - heritage_story_uri: str
        - authenticity_report_uri: str
        - pricing_recommendation_uri: str
        - target_platforms: List[str] (default: ["etsy", "instagram", "whatsapp"])
    
    Outputs:
        - export_bundle.zip
        - export_manifest.json
    """
    
    AGENT_NAME = "PackagerAgent"
    AGENT_VERSION = "v1.0"
    
    # Platform constraints
    PLATFORM_LIMITS = {
        "etsy": {"title": 140, "description": 1000, "tags": 13},
        "amazon": {"title": 50, "description": 2000, "tags": 7},
        "instagram": {"caption": 2200, "hashtags": 30},
        "facebook": {"title": 80, "description": 500},
        "whatsapp": {"message": 500}
    }
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.logger.info(f"{self.AGENT_NAME} initialized")
    
    def get_agent_name(self) -> str:
        return self.AGENT_NAME
    
    def get_agent_version(self) -> str:
        return self.AGENT_VERSION
    
    def validate_inputs(self, inputs: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate PackagerAgent inputs"""
        is_valid, error_msg = super().validate_inputs(inputs)
        if not is_valid:
            return is_valid, error_msg
        
        if "heritage_story_uri" not in inputs:
            return False, "Missing required field: heritage_story_uri"
        if "heritage_story_uri" not in inputs:
            return False, "Missing required field: heritage_story_uri"
        
        return True, None
    
    def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute packaging.
        
        Returns:
            {
                "export_bundle_uri": str,
                "export_manifest_uri": str,
                "platforms_packaged": List[str]
            }
        """
        mission_id = inputs["mission_id"]
        image_id = inputs["image_id"]
        heritage_story_uri = inputs["heritage_story_uri"]
        pricing_uri = inputs.get("pricing_recommendation_uri")
        auth_uri = inputs.get("authenticity_report_uri")
        target_platforms = inputs.get("target_platforms", ["etsy", "instagram", "whatsapp"])
        
        # Load artifacts
        with open(heritage_story_uri, "r", encoding="utf-8") as f:
            story_text = f.read()
            
        pricing = {}
        if pricing_uri:
            try:
                with open(pricing_uri, "r", encoding="utf-8") as f:
                    pricing = json.load(f)
            except Exception as e:
                self.logger.warning(f"Could not load pricing artifact: {e}")
        
        auth_warning = None
        if auth_uri:
            with open(auth_uri, "r", encoding="utf-8") as f:
                auth_report = json.load(f)
                if auth_report.get("requires_human_review"):
                    auth_warning = f"⚠️ Authenticity score: {auth_report['authenticity_score']}/100 - Human review recommended"
        
        self.logger.info(f"Packaging for platforms: {target_platforms}")
        
        # Generate platform outputs
        platforms = {}
        for platform in target_platforms:
            platform_data = self._format_platform(
                platform,
                story_text,
                pricing,
                auth_warning
            )
            platforms[platform] = platform_data
        
        # Create export bundle
        bundle_path = self._create_bundle(
            mission_id,
            image_id,
            platforms,
            story_text
        )
        
        # Create manifest
        manifest = {
            "image_id": image_id,
            "bundle_uri": str(bundle_path),
            "platforms": platforms,
            "auth_warning": auth_warning,
            "created_at": get_current_timestamp(),
            "agent_version": self.AGENT_VERSION
        }
        
        manifest_path = self.create_artifact(
            mission_id=mission_id,
            artifact_name="export_manifest.json",
            data=manifest,
            validate=True
        )
        
        return {
            "export_bundle_uri": str(bundle_path),
            "export_manifest_uri": str(manifest_path),
            "platforms_packaged": target_platforms
        }
    
    def _format_platform(
        self,
        platform: str,
        story: str,
        pricing: Dict[str, Any],
        auth_warning: Optional[str]
    ) -> Dict[str, Any]:
        """Format content for specific platform"""
        
        # Extract title from story (first heading or first sentence)
        title = self._extract_title(story)
        
        # Clean story for description
        description = self._clean_story(story)
        
        # Generate tags/keywords
        tags = self._generate_tags(story, pricing)
        
        if platform == "etsy":
            return {
                "title": self._truncate(title, self.PLATFORM_LIMITS["etsy"]["title"]),
                "description": self._truncate(description, self.PLATFORM_LIMITS["etsy"]["description"]),
                "tags": tags[:self.PLATFORM_LIMITS["etsy"]["tags"]],
                "suggested_images": ["original", "web", "thumb"],
                "price": pricing.get("recommended_price", "On Request"),
                "currency": pricing.get("currency", "INR")
            }
        
        elif platform == "amazon":
            return {
                "title": self._truncate(title, self.PLATFORM_LIMITS["amazon"]["title"]),
                "description": self._truncate(description, self.PLATFORM_LIMITS["amazon"]["description"]),
                "tags": tags[:self.PLATFORM_LIMITS["amazon"]["tags"]],
                "suggested_images": ["original", "web"],
                "price": pricing.get("recommended_price", "On Request"),
                "currency": pricing.get("currency", "INR")
            }
        
        elif platform == "instagram":
            caption = f"{description[:300]}...\n\n"
            if auth_warning:
                caption += f"{auth_warning}\n\n"
            
            hashtags = ["#" + tag.replace(" ", "") for tag in tags[:self.PLATFORM_LIMITS["instagram"]["hashtags"]]]
            caption += " ".join(hashtags)
            
            final_caption = self._truncate(caption, self.PLATFORM_LIMITS["instagram"]["caption"])
            
            return {
                "title": "Instagram Caption", 
                "description": final_caption,
                "tags": hashtags,
                "suggested_images": ["web"]
            }
        
        elif platform == "whatsapp":
            message = f"🎨 *{title}*\n\n{description[:200]}...\n\n"
            
            price_val = pricing.get('recommended_price')
            if price_val:
                message += f"💰 Price: {pricing.get('currency', 'INR')} {price_val}\n"
            else:
                message += "💰 Price: Available on Request\n"
                
            if auth_warning:
                message += f"\n{auth_warning}"
            
            final_message = self._truncate(message, self.PLATFORM_LIMITS["whatsapp"]["message"])
            
            return {
                "title": title, 
                "description": final_message,
                "tags": [],
                "suggested_images": ["web"]
            }
        
        else:
            # Generic format
            return {
                "title": title,
                "description": description,
                "tags": tags[:10],
                "suggested_images": ["original"]
            }
    
    def _extract_title(self, story: str) -> str:
        """Extract title from story"""
        lines = story.split("\n")
        for line in lines:
            line = line.strip()
            if line.startswith("#"):
                return line.lstrip("#").strip()
            elif line and len(line) > 10:
                # Use first substantial sentence
                return line.split(".")[0].strip()
        return "Traditional Heritage Craft"
    
    def _clean_story(self, story: str) -> str:
        """Clean story for description"""
        # Remove markdown headers
        lines = []
        for line in story.split("\n"):
            if not line.strip().startswith("#"):
                # Remove citation markers
                line = line.replace("[source:", "").replace("]", "")
                if line.strip():
                    lines.append(line.strip())
        
        return " ".join(lines)
    
    def _generate_tags(self, story: str, pricing: Dict[str, Any]) -> List[str]:
        """Generate SEO tags"""
        tags = [
            "handmade",
            "heritage",
            "traditional",
            "artisan",
            "craft",
            "authentic",
            "cultural"
        ]
        
        # Add quality level
        quality = pricing.get("quality_level", "")
        if quality:
            tags.append(quality)
        
        # Extract keywords from story
        keywords = ["pottery", "textile", "wood", "metal", "clay", "silk", "cotton"]
        story_lower = story.lower()
        for keyword in keywords:
            if keyword in story_lower and keyword not in tags:
                tags.append(keyword)
        
        return tags
    
    def _truncate(self, text: str, max_length: int) -> str:
        """Truncate text to max length"""
        if len(text) <= max_length:
            return text
        return text[:max_length-3] + "..."
    
    def _create_bundle(
        self,
        mission_id: str,
        image_id: str,
        platforms: Dict[str, Dict[str, Any]],
        story: str
    ) -> Path:
        """Create export bundle ZIP"""
        
        # Create temp directory for bundle contents
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Save story
            story_file = temp_path / "heritage_story.txt"
            story_file.write_text(story, encoding="utf-8")
            
            # Save platform files
            platforms_dir = temp_path / "platforms"
            platforms_dir.mkdir()
            
            for platform, data in platforms.items():
                platform_file = platforms_dir / f"{platform}.json"
                platform_file.write_text(
                    json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8"
                )
                
                # Also create text version
                text_content = self._platform_to_text(platform, data)
                text_file = platforms_dir / f"{platform}.txt"
                text_file.write_text(text_content, encoding="utf-8")
            
            # Create ZIP
            bundle_filename = f"{image_id}_export_bundle.zip"
            bundle_path = self.artifact_manager.get_mission_dir(mission_id) / "packager" / bundle_filename
            bundle_path.parent.mkdir(parents=True, exist_ok=True)
            
            with ZipFile(bundle_path, "w", ZIP_DEFLATED) as zf:
                zf.write(story_file, "heritage_story.txt")
                for file in platforms_dir.iterdir():
                    zf.write(file, f"platforms/{file.name}")
            
            self.logger.info(f"Created export bundle: {bundle_path}")
            return bundle_path
    
    def _platform_to_text(self, platform: str, data: Dict[str, Any]) -> str:
        """Convert platform data to readable text"""
        lines = []
        
        if "title" in data:
            lines.append(f"Title: {data['title']}")
        if "description" in data:
            lines.append(f"\nDescription:\n{data['description']}")
        if "caption" in data:
            lines.append(f"\nCaption:\n{data['caption']}")
        if "message" in data:
            lines.append(f"\nMessage:\n{data['message']}")
        if "tags" in data:
            lines.append(f"\nTags: {', '.join(data['tags'])}")
        if "price" in data:
            lines.append(f"\nPrice: {data.get('currency', '')} {data['price']}")
        
        return "\n".join(lines)
