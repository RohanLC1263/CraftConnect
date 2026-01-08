"""
Demo Runner for Hackathon
=========================
Quick CLI demo of the hybrid vision analyzer.

Usage:
    python tests/demo_runner.py path/to/craft.jpg
"""

import sys
from app.api.gemini_vision import GeminiVisionAnalyzer

def run_demo(image_path: str):
    analyzer = GeminiVisionAnalyzer()
    result = analyzer.analyze_craft(image_path)

    if "error" in result:
        print(f"❌ Analysis failed: {result['error']}")
    else:
        print("🎨 CraftConnect Vision Demo")
        print("=" * 40)
        print(f"Craft Type: {result['craft_type']}")
        print(f"Region: {result['region']}")
        print(f"Quality Level: {result['quality_level']}")
        print(f"Materials: {', '.join(result['materials'])}")
        print(f"Techniques: {', '.join(result['techniques'])}")
        print(f"Market Appeal: {result['market_appeal']}/10")
        print(f"Authenticity: {result['authenticity_confidence']}%")
        print("\nUnique Features:", result['unique_features'])
        print("Cultural Significance:", result['cultural_significance'])
        print("Fusion Potential:", result['fusion_potential'])
        print("=" * 40)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tests/demo_runner.py path/to/craft.jpg")
    else:
        run_demo(sys.argv[1])
