"""
Local Vision Model - BLIP-2 Integration

Provides offline vision analysis using Salesforce BLIP-2 model.
No API costs, unlimited usage, runs on CPU.
"""

import logging
from typing import Dict, Any, Optional
from PIL import Image
import re

logger = logging.getLogger(__name__)


class LocalVisionModel:
    """
    Local vision model using BLIP for craft analysis.
    
    This is a fallback/testing alternative to Gemini Vision API.
    Uses Salesforce BLIP (base) model - more stable than BLIP-2.
    """
    
    def __init__(self):
        self.model = None
        self.processor = None
        self.initialized = False
        logger.info("LocalVisionModel initialized (lazy loading)")
    
    def _load_model(self):
        """Lazy load the model (only when first needed)"""
        if self.initialized:
            return
        
        try:
            logger.info("Loading BLIP model (this may take a minute on first run)...")
            from transformers import BlipProcessor, BlipForConditionalGeneration
            
            # Use BLIP (base) instead of BLIP-2 for better compatibility
            model_name = "Salesforce/blip-image-captioning-large"
            
            self.processor = BlipProcessor.from_pretrained(model_name)
            self.model = BlipForConditionalGeneration.from_pretrained(model_name)
            
            self.initialized = True
            logger.info("✅ BLIP model loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load BLIP model: {e}")
            raise RuntimeError(
                "BLIP model failed to load. "
                "Install dependencies: pip install transformers torch pillow"
            )
    
    def analyze_craft(self, image_path: str) -> Dict[str, Any]:
        """
        Analyze craft image using BLIP-2.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Dict with craft analysis (same format as Gemini)
        """
        self._load_model()
        
        try:
            logger.info(f"🔍 BLIP: Starting analysis of {image_path}")
            
            # Load image
            image = Image.open(image_path).convert("RGB")
            logger.info(f"✅ Image loaded: {image.size[0]}x{image.size[1]} pixels")
            
            # Generate detailed description
            logger.info("🤖 BLIP: Generating description...")
            description = self._generate_description(image)
            logger.info(f"📝 BLIP output: {description[:100]}...")
            
            # Parse description into structured format
            logger.info("🔧 Parsing description into Gemini-compatible format...")
            result = self._parse_description(description)
            
            # Log results
            craft_type = result.get('craft_type', 'unknown')
            confidence = result.get('confidence', 0.0)
            logger.info(f"✅ BLIP Analysis Complete!")
            logger.info(f"   Craft Type: {craft_type}")
            logger.info(f"   Confidence: {confidence}")
            logger.info(f"   Materials: {[m.get('name', 'unknown') for m in result.get('materials', [])]}")
            logger.info(f"   Region: {result.get('region', 'unknown')}")
            
            # Add warning if confidence is low
            if confidence < 0.5:
                logger.warning(f"⚠️ Low confidence ({confidence}) - results may be inaccurate")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ BLIP analysis failed: {e}")
            logger.error(f"   Returning fallback response")
            return self._fallback_response()
    
    def _generate_description(self, image: Image.Image) -> str:
        """Generate detailed description using BLIP"""
        
        # Craft-specific prompt for BLIP
        prompt = "a photograph of traditional Indian handicraft"
        
        inputs = self.processor(image, text=prompt, return_tensors="pt")
        
        # Generate with longer output
        outputs = self.model.generate(
            **inputs,
            max_length=100,
            num_beams=5
        )
        
        description = self.processor.decode(outputs[0], skip_special_tokens=True)
        
        logger.debug(f"BLIP description: {description}")
        return description
    
    def _parse_description(self, description: str) -> Dict[str, Any]:
        """
        Parse BLIP description into Gemini-compatible format.
        
        VisionAgent expects Gemini's raw format, not the final schema.
        """
        
        # Extract craft type (look for keywords)
        craft_type = self._extract_craft_type(description)
        
        # Extract materials
        materials_list = self._extract_materials(description)
        
        # Extract region
        region = self._extract_region(description)
        
        # Extract techniques (basic)
        techniques_list = self._extract_techniques(description)
        
        # Return in Gemini's raw format (VisionAgent will transform it)
        return {
            "craft_type": craft_type,
            "confidence": 0.6,
            "materials": [{"name": mat} for mat in materials_list],
            "techniques": [{"name": tech} for tech in techniques_list],
            "region": region,
            "description": description
        }
    
    def _extract_craft_type(self, text: str) -> str:
        """Extract craft type from description"""
        text_lower = text.lower()
        
        # Common craft types
        craft_keywords = {
            "painting": ["painting", "artwork", "folk art", "mural"],
            "sculpture": ["sculpture", "statue", "figurine", "idol"],
            "pottery": ["pottery", "ceramic", "terracotta", "clay"],
            "textile": ["textile", "fabric", "cloth", "weaving"],
            "jewelry": ["jewelry", "ornament", "necklace", "bracelet"],
            "metalwork": ["metal", "brass", "bronze", "copper"],
            "woodwork": ["wood", "carving", "wooden"]
        }
        
        for craft_type, keywords in craft_keywords.items():
            if any(kw in text_lower for kw in keywords):
                return f"Traditional {craft_type.title()}"
        
        return "Traditional Indian Handicraft"
    
    def _extract_materials(self, text: str) -> list:
        """Extract materials from description"""
        text_lower = text.lower()
        
        material_keywords = {
            "natural pigments": ["pigment", "natural color", "dye"],
            "paper": ["paper", "parchment"],
            "cloth": ["cloth", "fabric", "cotton", "silk"],
            "brass": ["brass"],
            "bronze": ["bronze"],
            "wood": ["wood", "wooden"],
            "clay": ["clay", "terracotta"],
            "stone": ["stone", "marble"],
            "metal": ["metal", "metallic"]
        }
        
        found_materials = []
        for material, keywords in material_keywords.items():
            if any(kw in text_lower for kw in keywords):
                found_materials.append(material)
        
        return found_materials if found_materials else ["traditional materials"]
    
    def _extract_region(self, text: str) -> str:
        """Extract region from description"""
        text_lower = text.lower()
        
        # Common Indian craft regions
        regions = {
            "Rajasthan": ["rajasthan", "jaipur", "udaipur"],
            "Bihar": ["bihar", "mithila", "madhubani"],
            "West Bengal": ["bengal", "kolkata"],
            "Gujarat": ["gujarat", "kutch"],
            "Tamil Nadu": ["tamil", "tanjore", "thanjavur"],
            "Uttar Pradesh": ["uttar pradesh", "varanasi", "lucknow"],
            "Karnataka": ["karnataka", "mysore"]
        }
        
        for region, keywords in regions.items():
            if any(kw in text_lower for kw in keywords):
                return f"{region}, India"
        
        return "India"
    
    def _extract_techniques(self, text: str) -> list:
        """Extract techniques from description"""
        text_lower = text.lower()
        
        technique_keywords = {
            "hand-painted": ["painted", "painting"],
            "carved": ["carved", "carving"],
            "woven": ["woven", "weaving"],
            "cast": ["cast", "casting"],
            "embroidered": ["embroidered", "embroidery"]
        }
        
        found_techniques = []
        for technique, keywords in technique_keywords.items():
            if any(kw in text_lower for kw in keywords):
                found_techniques.append(technique)
        
        return found_techniques if found_techniques else ["traditional handcraft techniques"]
    
    def _fallback_response(self) -> Dict[str, Any]:
        """Fallback response if analysis fails (Gemini-compatible format)"""
        return {
            "craft_type": "Traditional Indian Handicraft",
            "confidence": 0.3,
            "materials": [{"name": "traditional materials"}],
            "techniques": [{"name": "traditional handcraft techniques"}],
            "region": "India",
            "description": "Unable to analyze image"
        }
