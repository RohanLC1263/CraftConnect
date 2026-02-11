
import sys
import os
import logging
import asyncio

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agents.conversation_agent import ConversationAgent

# Configure logging
logging.basicConfig(level=logging.INFO)

async def test_conversation_agent():
    print("Initializing ConversationAgent...")
    agent = ConversationAgent()
    
    # Test 1: Understand (En -> Hindi) + TTS
    print("\n--- Test 1: Understand (En -> Hindi) + TTS ---")
    input_understand = {
        "mode": "understand",
        "text": "How much for the wooden elephant?",
        "target_language": "Hindi",
        "mission_id": "test_mission_001"
    }
    try:
        result = await agent.execute(input_understand)
        print("Result:", result)
        if "audio_url" in result:
            print(f"Audio Generated: {result['audio_url']}")
        else:
            print("No audio generated (TTS failed or skipped)")
    except Exception as e:
        print(f"FAILED: {e}")

    # Test 2: Reply (Hindi -> English)
    print("\n--- Test 2: Reply (Hindi -> English) ---")
    input_reply = {
        "mode": "reply",
        "text": "Yeh haathi 500 rupaye ka hai aur bilkul asli wood hai.", 
        "source_language": "Hindi"
    }
    try:
        result = await agent.execute(input_reply)
        print("Result:", result)
    except Exception as e:
        print(f"FAILED: {e}")

if __name__ == "__main__":
    asyncio.run(test_conversation_agent())
