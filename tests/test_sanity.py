"""
Basic sanity tests to ensure project structure integrity.
"""
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


def test_imports_core():
    """Test that core modules can be imported."""
    try:
        from app.core import craft_analyzer
        assert craft_analyzer.CraftAnalyzer is not None
    except ImportError as e:
        assert False, f"Failed to import craft_analyzer: {e}"


def test_imports_api():
    """Test that API modules can be imported."""
    try:
        from app.api import gemini_vision
        assert gemini_vision.GeminiVision is not None
    except ImportError as e:
        assert False, f"Failed to import gemini_vision: {e}"


def test_data_files_exist():
    """Test that critical data files exist."""
    heritage_db = PROJECT_ROOT / "app" / "data" / "heritage_database.json"
    assert heritage_db.exists(), f"Heritage database not found at {heritage_db}"


def test_mission_backend_imports():
    """Test that mission backend can be imported."""
    try:
        from app import main
        assert main.app is not None
    except ImportError as e:
        assert False, f"Failed to import app.main: {e}"
