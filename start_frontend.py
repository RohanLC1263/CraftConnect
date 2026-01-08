"""
Fixed Streamlit launcher - adds project root to path before importing.
"""
import sys
from pathlib import Path

# CRITICAL: Add project root to path FIRST
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

print(f"Added to Python path: {PROJECT_ROOT}")
print(f"Python path: {sys.path[:3]}")

# Now import and run streamlit
from streamlit.web import cli as stcli

if __name__ == "__main__":
    sys.argv = [
        "streamlit",
        "run",
        str(PROJECT_ROOT / "app" / "main.py"),
        "--server.port=8501",
        "--server.address=localhost"
    ]
    sys.exit(stcli.main())
