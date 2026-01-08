
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from app.agents.vector_store import ChromaVectorStore

logging.basicConfig(level=logging.INFO)

def test_chroma():
    print("Initializing ChromaVectorStore...")
    try:
        store = ChromaVectorStore(persist_directory="test_chroma_db")
    except Exception as e:
        print(f"Failed to init store: {e}")
        return

    if store.client is None:
        print("ChromaDB client is None (not installed?)")
        return

    print("Adding document...")
    doc = {
        "id": "test_1",
        "text": "This is a test document.",
        "metadata": {
            "category": "test_cat",
            "craft_name": "Test Craft",
            "region": "Test Region",
            "url": "", # Replaced None with empty string
            "craft_class": "TEST_CRAFT"
        }
    }
    
    try:
        store.add_documents([doc], source="test")
        print("Document added successfully.")
    except Exception as e:
        print(f"Failed to add document: {e}")
        import traceback
        traceback.print_exc()

    print("Querying...")
    try:
        results = store.query("test", k=1)
        print(f"Query results: {results}")
    except Exception as e:
        print(f"Failed to query: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_chroma()
