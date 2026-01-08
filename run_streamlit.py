"""
Simple launcher for Streamlit app that fixes import paths.
"""
import sys
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

# Now run streamlit
if __name__ == "__main__":
    import streamlit.web.cli as stcli
    import sys
    
    sys.argv = ["streamlit", "run", str(PROJECT_ROOT / "app" / "main.py")]
    sys.exit(stcli.main())
