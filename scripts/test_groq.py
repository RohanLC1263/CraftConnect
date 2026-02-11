"""Test Groq backend initialization and generation"""
import os
import sys
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

print("=" * 60)
print("GROQ BACKEND DIAGNOSTIC")
print("=" * 60)

# Check environment
groq_key = os.getenv("GROQ_API_KEY")
groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

print(f"\n1. Environment Check:")
print(f"   GROQ_API_KEY present: {bool(groq_key)}")
print(f"   GROQ_API_KEY length: {len(groq_key) if groq_key else 0}")
print(f"   GROQ_MODEL: {groq_model}")

# Try importing Groq SDK
print(f"\n2. Groq SDK Import:")
try:
    from groq import Groq
    print("   ✓ Groq SDK imported successfully")
except Exception as e:
    print(f"   ✗ Failed to import Groq SDK: {e}")
    sys.exit(1)

# Try creating client
print(f"\n3. Groq Client Creation:")
try:
    client = Groq(api_key=groq_key)
    print("   ✓ Groq client created successfully")
except Exception as e:
    print(f"   ✗ Failed to create Groq client: {e}")
    sys.exit(1)

# Try a simple generation
print(f"\n4. Test Generation:")
try:
    response = client.chat.completions.create(
        model=groq_model,
        messages=[{"role": "user", "content": "Say 'Hello from Groq!' and nothing else."}],
        max_tokens=20,
        temperature=0.3
    )
    text = response.choices[0].message.content
    print(f"   ✓ Generation successful!")
    print(f"   Response: {text}")
    print(f"   Tokens used: {response.usage.total_tokens if hasattr(response, 'usage') else 'N/A'}")
except Exception as e:
    print(f"   ✗ Generation failed: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✓ ALL GROQ TESTS PASSED")
print("=" * 60)
