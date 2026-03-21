CraftConnect

AI-powered platform that helps traditional Indian folk artisans create professional marketplace listings through multilingual voice interviews and computer vision.


What It Does
CraftConnect removes the language and technology barrier between traditional Indian artisans and global e-commerce platforms. An artisan uploads a photo of their craft, answers a few voice questions in Hindi or Kannada, and receives a fully structured marketplace listing — complete with cultural context, tags, and a PDF report — without needing to type a single word.

Demo

📹 Demo video coming soon

Supported artforms: Gond, Kalighat, Kangra, Kerala Mural, Madhubani, Pichwai, Warli
Supported languages: Hindi (hi), Kannada (kn), English (en — conversation assistant and TTS)

Architecture
Image Upload
     │
     ▼
CraftClassifierAgent          ← Custom ViT-B/16 (ONNX) — 89.51% validation accuracy
     │
     ▼
VisualGroundingAgent          ← AWS Bedrock Nova Lite (multimodal visual extraction)
     │
     ▼
RAGRetrieverAgent             ← ChromaDB + sentence-transformers (cultural heritage docs)
     │
     ▼
StoryGenerationAgent          ← LLMRouter (Nova 2 → Groq → Gemini → Ollama)
     │
     ▼
ListingContentAssistant       ← LLMRouter (Nova 2 → Groq → Gemini → Ollama)
     │
     ▼
MarketplaceReadinessAgent     ← LLMRouter (quality validation and compliance check)
     │
     ▼
PDF Report + Marketplace Listing
Voice Interview Pipeline:
Voice Input (Hindi / Kannada)
     │
Groq Whisper STT (whisper-large-v3)
     │
CustomizationInterviewAgent
     │
Listing Generation from Interview
LLMRouter Fallback Chain:
Nova 2 Lite → Groq (llama-3.3-70b) → Gemini (gemini-1.5-flash) → Ollama (mistral:7b) → Mock

Tech Stack
LayerTechnologyBackendFastAPI 0.115.0, Python 3.10+, UvicornFrontendReact 19.2.0, TypeScript 5.4.0, Vite, Tailwind CSS 3.4.16ClassificationCustom ViT-B/16 → ONNX Runtime 1.19.2Visual GroundingAWS Bedrock Nova Lite (apac.amazon.nova-lite-v1:0)Listing GenerationAWS Bedrock Nova 2 Lite (amazon.nova-2-lite-v1:0) via LLMRouterSTTGroq Whisper (whisper-large-v3) + faster-whisper (local fallback)RAGChromaDB 1.5.2 + sentence-transformersPrimary DBSupabase (missions, listings)Interview DBSQLitePDF GenerationReportLab 4.0+i18ni18next 25.7.3

Key Results
MetricResultViT classifier accuracy89.51% validation accuracy (best of 15 epochs)Artforms supported7 (Gond, Kalighat, Kangra, Kerala Mural, Madhubani, Pichwai, Warli)Voice interview languages2 (Hindi, Kannada)Listing quality (manual eval)8.5–9/10 across language tests

Project Structure
CraftConnect/
├── app/                        # FastAPI backend
│   ├── agents/                 # AI agent pipeline
│   ├── routers/                # API endpoints
│   ├── services/               # PDF generation, STT, TTS
│   ├── llm_backends/           # Nova, Gemini, Groq, Ollama adapters
│   ├── database/               # SQLite interview DB
│   └── knowledge/              # RAG document loader
├── craftconnect-frontend/      # React frontend (Vite)
├── craft_classifier_agent/     # ViT ONNX inference pipeline
├── models/                     # Model artifacts (gitignored)
├── migrations/                 # SQLite schema migrations
├── scripts/                    # Benchmarks, QA, utilities
├── docs/                       # API guide, technical documentation
├── audio/                      # Interview question audio files
└── fonts/                      # PDF font assets

Quick Start
Prerequisites

Python 3.10+
Node.js 18+
AWS account with Bedrock access (Nova Lite + Nova 2 Lite)
Supabase project
Groq API key

1. Clone and set up environment
bashgit clone https://github.com/RohanLC1263/CraftConnect.git
cd CraftConnect
python -m venv .venv
.venv\Scripts\activate       # Windows
# or
source .venv/bin/activate    # Linux/Mac
pip install -r requirements.txt
2. Configure environment variables
bashcp .env.example .env
# Fill in your keys in .env
3. Download model files
The ViT classifier model is hosted on HuggingFace:
bashpip install huggingface_hub
python -c "
from huggingface_hub import hf_hub_download
import shutil, os
os.makedirs('models/vit_paintings_v1', exist_ok=True)
for f in ['vit_best.onnx', 'vit_best.onnx.data', 'class_index.json']:
    path = hf_hub_download(repo_id='RohanLC/craftconnect-vit', filename=f)
    shutil.copy(path, f'models/vit_paintings_v1/{f}')
print('Model files downloaded.')
"
4. Run database migrations
bashpython scripts/run_interview_migrations.py
5. Start the backend
bashuvicorn app.main:app --reload --host 0.0.0.0 --port 8000
6. Start the frontend
bashcd craftconnect-frontend
npm install
npm run dev
Frontend runs at http://localhost:5173
Backend API at http://localhost:8000
Docker (alternative)
bashdocker build -t craftconnect .
docker run --env-file .env.production -p 8080:8080 craftconnect

Environment Variables
Copy .env.example to .env and fill in the values:
VariableDescriptionAWS_ACCESS_KEY_IDAWS IAM access keyAWS_SECRET_ACCESS_KEYAWS IAM secret keyAWS_SESSION_TOKENAWS session token (if using temporary credentials)BEDROCK_REGIONAWS region for Bedrock (e.g. us-east-1)NOVA2_MODEL_IDNova 2 model IDNOVA2_INFERENCE_PROFILENova 2 cross-region inference profile ARNGEMINI_API_KEYGoogle Gemini API keyGROQ_API_KEYGroq API key (Whisper STT + LLM fallback)SUPABASE_URLSupabase project URL
| SUPABASE_KEY | Supabase service role key |
| CRAFTCONNECT_DATA_DIR | Local data directory (default: data) |
| WHISPER_MODEL_SIZE | Whisper model size for local STT (default: base) |
| DEMO_MODE | Enable demo mode without auth (default: false) |

API Endpoints
MethodEndpointDescriptionGET/api/healthHealth checkPOST/api/missionCreate new mission (upload image)GET/api/missionsList all missionsGET/api/mission/{id}/statusPoll mission statusGET/api/mission/{id}/reportGet mission report JSONGET/api/mission/{id}/report/pdfDownload PDF reportPOST/api/interview/initializeStart voice interviewPOST/api/interview/submit-answerSubmit voice answerPOST/api/mission/{id}/listing/generate-from-interviewGenerate listing from interviewPOST/api/conversation/understandMultilingual conversation assistantPOST/api/explain/ttsText-to-speech explanation
Full API documentation: docs/API_TESTING_GUIDE.md

Model
The ViT-B/16 classifier is available on HuggingFace:
RohanLC/craftconnect-vit

Architecture: ViT-B/16 fine-tuned on Indian handicraft dataset
Format: ONNX (exported from PyTorch vit_b_16, optimized for CPU inference)
Accuracy: 89.51% validation accuracy across 7 artform classes (Epoch 15 of 15, verified from training log)


License
MIT License — see LICENSE for details.

Author
Built by Rohan L C .