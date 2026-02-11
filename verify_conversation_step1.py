
import sys
import os
import logging

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agents.conversation_agent import ConversationAgent

# Configure logging
logging.basicConfig(level=logging.INFO)

def test_conversation_agent():
    print("Initializing ConversationAgent...")
    agent = ConversationAgent()
    
    # Test 1: Understand (En -> Hindi)
    print("\n--- Test 1: Understand (En -> Hindi) ---")
    input_understand = {
        "mode": "understand",
        "text": "How much for the wooden elephant?",
        "target_language": "Hindi"
    }
    try:
        result = agent.execute(input_understand)
        print("Result:", result)
    except Exception as e:
        print(f"FAILED: {e}")

    # Test 2: Reply (Hindi -> English)
    print("\n--- Test 2: Reply (Hindi -> English) ---")
    input_reply = {
        "mode": "reply",
        "text": "Yeh haathi 500 rupaye ka hai aur bilkul asli wood hai.", # This elephant is for 500 rupees and is real wood.
        "source_language": "Hindi"
    }
    try:
        result = agent.execute(input_reply)
        print("Result:", result)
    except Exception as e:
        print(f"FAILED: {e}")

if __name__ == "__main__":
    test_conversation_agent()
