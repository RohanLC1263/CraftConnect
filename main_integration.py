# craftconnect/app/main_integration.py
"""
CraftConnect Core Integration Pipeline
Connects: Upload → Vision Analysis → Content Generation → Export
Simplified for hackathon deadline - working functionality only
"""
import asyncio
import logging
import os
import json
import time
from typing import Dict, Any, Optional
from pathlib import Path
import streamlit as st
from PIL import Image
import io

# Import your existing modules
from app.api.gemini_vision import GeminiVisionAnalyzer
from app.api.content_generator import ContentGenerator
from app.api.export_manager import ExportManager
from app.core.cultural_validator import CulturalValidator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CraftConnectPipeline:
    """Simplified pipeline that actually works"""
    
    def __init__(self):
        self.vision_analyzer = GeminiVisionAnalyzer()
        self.content_generator = ContentGenerator()
        self.export_manager = ExportManager()
        self.cultural_validator = CulturalValidator()
        
    async def process_craft_image(self, image_file, craft_id: str = None) -> Dict[str, Any]:
        """Main pipeline: Image → Analysis → Content → Export"""
        if craft_id is None:
            craft_id = f"craft_{int(time.time())}"
            
        logger.info(f"Starting pipeline for {craft_id}")
        
        try:
            # Step 1: Save uploaded image temporarily
            temp_path = f"temp_{craft_id}.jpg"
            with open(temp_path, "wb") as f:
                f.write(image_file.getvalue())
            
            # Step 2: Vision Analysis
            st.info("🔍 Analyzing craft image with AI...")
            vision_result = await self.vision_analyzer.analyze_craft_async(temp_path)
            
            if "error" in vision_result:
                return {"error": "Vision analysis failed", "details": vision_result}
            
            # Step 3: Cultural Validation
            st.info("🏛️ Validating cultural authenticity...")
            cultural_result = await self.cultural_validator.validate(vision_result)
            
            # Step 4: Content Generation
            st.info("✍️ Generating cultural stories and marketing content...")
            content_result = await self.content_generator.generate_content(
                vision_result, 
                {"authenticity": cultural_result}
            )
            
            if "_error" in content_result:
                return {"error": "Content generation failed", "details": content_result}
            
            # Step 5: Combine all data
            craft_data = {
                "craft_id": craft_id,
                "analysis": vision_result,
                "cultural_validation": cultural_result,
                "content": content_result,
                "timestamp": time.time()
            }
            
            # Step 6: Generate exports
            st.info("📤 Preparing marketplace exports...")
            try:
                exports = self.export_manager.export_all(craft_data, craft_id)
                craft_data["exports"] = exports
            except Exception as e:
                logger.error(f"Export failed: {e}")
                craft_data["exports"] = {"error": str(e)}
            
            # Cleanup
            Path(temp_path).unlink(missing_ok=True)
            
            logger.info(f"Pipeline completed for {craft_id}")
            return craft_data
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            return {"error": f"Pipeline failed: {str(e)}"}

# Streamlit Interface
def main():
    st.set_page_config(
        page_title="CraftConnect - AI Heritage Lab",
        page_icon="🎨",
        layout="wide"
    )
    
    st.title("🎨 CraftConnect: AI Heritage Innovation Lab")
    st.markdown("Transform traditional crafts into global digital presence")
    
    # Initialize pipeline
    if 'pipeline' not in st.session_state:
        st.session_state.pipeline = CraftConnectPipeline()
    
    # File upload
    uploaded_file = st.file_uploader(
        "Upload craft image",
        type=['jpg', 'jpeg', 'png'],
        help="Upload a clear photo of your traditional craft"
    )
    
    if uploaded_file is not None:
        # Display uploaded image
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.image(uploaded_file, caption="Uploaded Craft", use_column_width=True)
        
        with col2:
            st.markdown("### Ready to analyze!")
            st.markdown("Click below to start AI analysis")
            
            if st.button("🚀 Start AI Analysis", type="primary"):
                start_time = time.time()
                
                # Run the pipeline
                with st.spinner("Processing your craft..."):
                    result = asyncio.run(
                        st.session_state.pipeline.process_craft_image(uploaded_file)
                    )
                
                processing_time = time.time() - start_time
                
                if "error" in result:
                    st.error(f"Analysis failed: {result['error']}")
                    if "details" in result:
                        with st.expander("Error Details"):
                            st.json(result["details"])
                else:
                    st.success(f"✅ Analysis completed in {processing_time:.1f} seconds!")
                    
                    # Store in session state
                    st.session_state.analysis_result = result
                    
                    # Display results
                    display_results(result)

def display_results(result: Dict[str, Any]):
    """Display analysis results in organized tabs"""
    
    tab1, tab2, tab3, tab4 = st.tabs(["🔍 Analysis", "📝 Content", "🏛️ Cultural", "📤 Exports"])
    
    with tab1:
        st.subheader("AI Vision Analysis")
        analysis = result.get("analysis", {})
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Craft Type", analysis.get("craft_type", "Unknown"))
            st.metric("Region", analysis.get("region", "Unknown"))
            st.metric("Quality Level", analysis.get("quality_level", "Unknown"))
        
        with col2:
            st.metric("Market Appeal", f"{analysis.get('market_appeal', 0)}/10")
            st.metric("Authenticity", f"{analysis.get('authenticity_confidence', 0)}%")
        
        with st.expander("Full Analysis Details"):
            st.json(analysis)
    
    with tab2:
        st.subheader("Generated Content")
        content = result.get("content", {})
        
        if "amazon" in content:
            st.markdown("#### Amazon Listing")
            st.write("**Title:**", content["amazon"].get("title", ""))
            st.write("**Description:**", content["amazon"].get("description", ""))
        
        if "etsy" in content:
            st.markdown("#### Etsy Listing")
            st.write("**Title:**", content["etsy"].get("title", ""))
            st.write("**Description:**", content["etsy"].get("description", ""))
        
        with st.expander("All Generated Content"):
            st.json(content)
    
    with tab3:
        st.subheader("Cultural Validation")
        cultural = result.get("cultural_validation", {})
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Authenticity Score", f"{cultural.get('score', 0)}/100")
            st.metric("Heritage Match", "✅" if cultural.get('heritage_match') else "⚠️")
        
        with col2:
            st.metric("Expert Review", "Required" if cultural.get('review_required') else "Passed")
        
        st.write("**Validation Reason:**", cultural.get('reason', ''))
        
        with st.expander("Full Cultural Analysis"):
            st.json(cultural)
    
    with tab4:
        st.subheader("Marketplace Exports")
        exports = result.get("exports", {})
        
        if "error" in exports:
            st.error(f"Export failed: {exports['error']}")
        else:
            st.success("✅ Exports generated successfully!")
            
            for platform, data in exports.items():
                if platform != "metadata":
                    st.markdown(f"#### {platform.title()} Export")
                    if isinstance(data, dict):
                        st.json(data)
                    else:
                        st.write(f"File: {data}")

if __name__ == "__main__":
    main()