import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

import google.generativeai as genai

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY not found in environment variables")

genai.configure(api_key=api_key)

print("\nGemini models available for TEXT generation (generateContent):\n")

for model in genai.list_models():
    if "generateContent" in model.supported_generation_methods:
        print(model.name)
