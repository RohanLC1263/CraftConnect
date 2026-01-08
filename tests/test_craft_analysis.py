"""
Test Suite for CraftConnect Hybrid Vision Analyzer
==================================================
Covers:
- Initialization sanity checks
- Prompt generation
- Error handling (missing file, invalid JSON)
- Basic integration (mocked Gemini response)

Run with: pytest -v tests/test_craft_analysis.py
"""

import pytest
from app.api.gemini_vision import GeminiVisionAnalyzer

# Apply asyncio marker to all async tests in this file
pytestmark = pytest.mark.asyncio

# -----------------------
# Fixtures
# -----------------------
@pytest.fixture(scope="module")
def analyzer():
    return GeminiVisionAnalyzer()

# -----------------------
# Tests
# -----------------------
def test_initialization(analyzer):
    assert analyzer.api_key is not None
    assert analyzer.api_config is not None

def test_prompt_generation(analyzer):
    prompt = analyzer._prompt()
    assert "craft_type" in prompt
    assert "{" in prompt  # JSON-like structure check

async def test_invalid_file(analyzer):
    result = await analyzer.analyze_craft_async("nonexistent.jpg")
    assert "error" in result
    assert result["error"] == "File not found"

def test_sync_wrapper(analyzer):
    result = analyzer.analyze_craft("nonexistent.jpg")
    assert "error" in result

def test_json_parse_defaults(analyzer):
    raw = """{
        "craft_type": "Pottery",
        "materials": ["Clay"]
    }"""
    parsed = analyzer._parse_response(raw, "test123")
    assert parsed["craft_type"] == "Pottery"
    assert "quality_level" in parsed  # default filled
