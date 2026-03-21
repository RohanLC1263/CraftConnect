# PROJECT_TECHNICAL_DOCUMENTATION

## SECTION 1 — Project Identity & Purpose

CraftConnect is an agentic AI system designed to analyze images of Indian handicrafts, retrieve cultural context via RAG, and generate factually grounded educational stories. The system solves the problem of preserving and documenting traditional Indian crafts by providing automated analysis, cultural context retrieval, and story generation that maintains factual accuracy through citation requirements and hallucination prevention. The end user is someone who wants to analyze or learn about Indian handicrafts - this could be researchers, museum curators, e-commerce sellers, or cultural heritage organizations. The core output is a comprehensive mission report containing visual analysis, cultural context, verified stories, authenticity assessments, and marketplace-ready content.

Tech Stack:
- **Languages**: Python 3.10+, TypeScript for frontend
- **Frameworks**: FastAPI (backend), React (frontend), Pydantic (data validation)
- **Major Libraries**: 
  - Backend: FastAPI, Uvicorn, Supabase (PostgreSQL), ChromaDB (vector store)
  - LLM: Google Generative AI (Gemini), Groq, Ollama, Transformers
  - Image Processing: Pillow, OpenCV, ViT (Vision Transformer)
  - Audio: pydub, gTTS, edge-tts
- **Cloud Services**: 
  - Google Cloud AI Platform (Gemini models)
  - Supabase (database + storage)
  - No AWS services currently in main codebase (but benchmark_nova.py exists for Nova 2 Lite testing)

## SECTION 2 — Directory Structure

```
CraftConnect/
├── README.md                    # Project documentation and setup guide
├── requirements.txt               # Python dependencies with version pinning
├── main.py                     # FastAPI application entry point
├── .env.example                 # Environment variable template
├── app/                         # Main backend application
│   ├── agents/                 # All AI agent implementations
│   │   ├── base_agent.py      # Abstract base class for all agents
│   │   ├── mission_orchestrator.py  # Main workflow coordinator
│   │   ├── listing_content_assistant.py  # Multi-call listing generation
│   │   ├── rag_retriever_agent.py  # RAG knowledge retrieval
│   │   ├── story_generation_agent.py  # Story synthesis with citations
│   │   ├── vision_agent.py      # Image classification using ViT
│   │   └── [20+ other specialized agents]
│   ├── llm_backends/           # LLM abstraction layer
│   │   ├── llm_router.py      # Ordered fallback chain
│   │   ├── gemini_backend.py   # Google Generative AI integration
│   │   ├── groq_backend.py      # Groq API integration
│   │   └── ollama_backend.py    # Local model support
│   ├── schemas/                 # Pydantic data models
│   │   ├── listing_content.py   # Listing draft structure
│   │   └── [other schema files]
│   ├── routers/                 # FastAPI route handlers
│   │   ├── studio_read.py     # Mission status and data retrieval
│   │   ├── studio_write.py    # Mission creation and updates
│   │   └── [other routers]
│   ├── services/                # Business logic layer
│   │   └── mission_service.py  # Mission orchestration service
│   └── core/                   # Core utilities
│       ├── supabase.py        # Database client
│       └── auth.py            # Authentication
├── craftconnect-frontend/          # React frontend application
│   ├── src/
│   │   ├── contexts/          # React context providers
│   │   ├── pages/             # Page components
│   │   └── lib/               # Utility functions
│   ├── package.json              # Node.js dependencies
│   └── vite.config.ts          # Vite build configuration
├── data/                        # Local storage directory
│   ├── missions/               # Mission results and artifacts
│   ├── temp/                   # Temporary upload storage
│   └── [other data directories]
├── models/                      # ML model files
├── scripts/                     # Utility and demo scripts
└── tests/                       # Test suite
```

**Folder purposes:**
- **frontend/**: React application with TypeScript, Vite build system
- **backend/**: FastAPI application with all business logic
- **agents/**: AI agent implementations (core processing logic)
- **data storage/**: Local file system for missions and artifacts
- **configuration/**: Environment and config files
- **utilities/**: Helper scripts and tools

## SECTION 3 — Data Flow (End to End)

1. **User Image Upload**: User uploads image via `/api/mission` endpoint in `main.py:204-260`
   - **Input**: UploadFile with image data
   - **Processing**: File saved to `data/temp/{mission_id}/` 
   - **Output**: Mission record created in Supabase with "pending" status
   - **Next**: Background task enqueued via `mission_service.execute_mission()`

2. **Mission Processing**: Background task executes `mission_service.execute_mission()` in `mission_service.py:62-149`
   - **Input**: mission_id, user_id, local_image_path, orchestrator instance
   - **Processing**: Status updated to "processing", idempotency check prevents duplicate runs
   - **Output**: Calls `orchestrator.run_mission()` with MissionInput object

3. **Agent Orchestration**: `MissionOrchestratorAgent.run_mission()` processes through pipeline
   - **Input**: MissionInput with mission_id and image_path
   - **Sequence**: 
     a. **Vision Analysis**: CraftClassifierAgent analyzes image, returns VisionOutput
     b. **RAG Retrieval**: RAGRetrieverAgent fetches cultural context, returns RAGRetrieval
     c. **Story Generation**: StoryGenerationAgent synthesizes narrative with citations, returns StoryOutput
     d. **Additional Agents**: Auth validation, marketplace analysis, listing generation, etc.
   - **Output**: MissionReport with all agent results

4. **Artifact Storage**: Each agent saves artifacts to `data/missions/{mission_id}/{agent_name}/`
   - **Storage**: Files uploaded to Supabase storage via `mission_service.py:116-130`
   - **Final Update**: Mission record updated with "completed" status and result JSON

5. **Frontend Polling**: React app polls `/api/mission/{mission_id}/status` via `studio_read.py:60-97`
   - **Input**: mission_id from URL params
   - **Processing**: Queries Supabase for mission status and agent results
   - **Output**: MissionReport data displayed in UI components

## SECTION 4 — Agent Architecture

### **BaseAgent** (`app/agents/base_agent.py`)
- **Class Name**: BaseAgent
- **Inherits From**: ABC (Abstract Base Class)
- **Single Responsibility**: Provide standardized agent interface with retry logic, error handling, artifact creation
- **Inputs**: Dict[str, Any] via `execute()` method
- **Outputs**: Dict[str, Any] via standardized response format
- **LLM Calls**: None directly (provides infrastructure for subclasses)
- **Retry Policy**: RetryPolicy with max_attempts=3, exponential backoff (2s→8s→32s), transient error detection
- **Communication**: Returns AgentResponse with status, output, error details, metadata

### **CraftClassifierAgent** (`craft_classifier_agent/agent.py`)
- **Class Name**: CraftClassifierAgent
- **Inherits From**: BaseAgent
- **Single Responsibility**: Classify Indian handicraft images using Vision Transformer
- **Inputs**: image_path (string) via execute()
- **Outputs**: VisionOutput with predictions, materials, techniques, regions
- **LLM Calls**: None (pure computer vision using ViT model)
- **Retry Policy**: BaseAgent default (3 attempts)
- **Communication**: Returns standardized AgentResponse with VisionOutput

### **RAGRetrieverAgent** (`app/agents/rag_retriever_agent.py`)
- **Class Name**: RAGRetrieverAgent
- **Inherits From**: BaseAgent
- **Single Responsibility**: Retrieve cultural context from vector database with semantic search
- **Inputs**: image_id, craft_identity via execute()
- **Outputs**: RAGRetrieval with retrievals, quality metrics, downstream instructions
- **LLM Calls**: None (vector database queries using ChromaDB/sentence-transformers)
- **Retry Policy**: BaseAgent default (3 attempts)
- **Communication**: Returns standardized AgentResponse with RAGRetrieval

### **StoryGenerationAgent** (`app/agents/story_generation_agent.py`)
- **Class Name**: StoryGenerationAgent
- **Inherits From**: BaseAgent
- **Single Responsibility**: Synthesize culturally accurate narratives with citation requirements
- **Inputs**: MissionInput with image_id, craft_identity, RAG context
- **Outputs**: StoryOutput with claims, provenance, agent version
- **LLM Calls**: 
  - **Model**: gemini-flash-latest (via LLMRouter)
  - **Prompt**: Built from RAG context with strict citation requirements
  - **Max Tokens**: 2000, **Temperature**: 0.4
- **Retry Policy**: BaseAgent default (3 attempts)
- **Communication**: Returns AgentResponse with StoryOutput

### **ListingContentAssistant** (`app/agents/listing_content_assistant.py`)
- **Class Name**: ListingContentAssistant
- **Inherits From**: None (helper class, not BaseAgent)
- **Single Responsibility**: Generate marketplace listing content via multi-call deterministic generation
- **Inputs**: craft_identity, validated_story, readiness_report, interview_context, interview_data, visual_grounding_data
- **Outputs**: {"draft": ListingContentDraft, "validation_report": Dict}
- **LLM Calls**: 
  - **4 generation calls**: title, short_description, full_description, bullets_and_tags
  - **Each call**: gemini-flash-latest via LLMRouter, max_tokens 50-800, temperature 0.2-0.4
  - **Interview extraction**: Additional LLM call if interview_data provided
- **Retry Policy**: Per-component 2 attempts each (lines 993, 1049, 1119, 1191)
- **Communication**: Direct dictionary return (not AgentResponse format)

### **MissionOrchestratorAgent** (`app/agents/mission_orchestrator.py`)
- **Class Name**: MissionOrchestratorAgent
- **Inherits From**: BaseAgent
- **Single Responsibility**: Coordinate end-to-end mission pipeline with fail-safe handling
- **Inputs**: MissionInput with mission_id, image_path
- **Outputs**: MissionReport with all agent results and audit trail
- **LLM Calls**: None (orchestration only, no direct LLM calls)
- **Retry Policy**: BaseAgent default (3 attempts)
- **Communication**: Returns AgentResponse with MissionReport

## SECTION 5 — LLM Integration Layer

### **LLMRouter** (`app/llm_backends/llm_router.py`)
- **Fallback Chain Order**: Groq → Gemini → Ollama → Mock
- **Fallback Conditions**:
  - **Groq**: Primary backend, used unless in cooldown or health check fails
  - **Gemini**: Fallback when Groq unavailable or quota exceeded
  - **Ollama**: Fallback when Groq+Gemini unavailable
  - **Mock**: Last resort, always succeeds
- **Cooldown Logic**: 60-second cooldown after backend failure
- **Model Identifiers**: 
  - **Groq**: Uses Groq API with model names from backend
  - **Gemini**: `gemini-flash-latest` (from GENAI_TEXT_MODEL env var)
  - **Ollama**: Local model names configured in backend
  - **Mock**: Always returns "Mock response for testing"
- **Prompt Construction**: Direct backend calls receive raw prompt strings
- **Response Parsing**: JSON extraction via regex patterns in `_extract_json_str()`
- **Retry Logic**: Automatic fallback with error type classification (quota, not_configured, service_unavailable)

### **Backend Classes**
- **GeminiBackend**: Google Generative AI integration, handles vision and text generation
- **GroqBackend**: Groq API integration, high-speed text generation
- **OllamaBackend**: Local model support, offline capability
- **MockBackend**: Testing fallback, deterministic responses

## SECTION 6 — Data Structures & Contracts

### **ListingContentDraft** (`app/schemas/listing_content.py`)
- **Class Name**: ListingContentDraft
- **Fields**:
  - `title: ListingField` - Required, product title
  - `short_description: Optional[ListingField]` - Brief tagline
  - `description: ListingField` - Required, full product description
  - `bullet_points: List[ListingField]` - Required, exactly 5 bullet points
  - `tags: List[str]` - Required, search keywords
  - `materials: ListingField` - User-required field
  - `care_instructions: ListingField` - User-required field
  - `artisan_attribution: ListingField` - Attribution information
  - `marketplace_hints: Dict[str, Any]` - Platform metadata
  - `decision_trace: Dict[str, Any]` - Hidden audit trail
- **Creation**: Consumed by ListingContentAssistant, saved by MissionCoordinator
- **API Boundary**: Crosses backend-frontend boundary via mission reports

### **MissionInput** (`app/agents/schemas.py`)
- **Class Name**: MissionInput
- **Fields**:
  - `mission_id: str` - Required, UUID
  - `image_path: str` - Required, local filesystem path
  - `user_hints: Optional[Dict[str, Any]]` - Optional context
- **Creation**: Consumed by MissionOrchestratorAgent
- **API Boundary**: Input to main orchestration pipeline

### **VisionOutput** (`app/agents/schemas.py`)
- **Class Name**: VisionOutput
- **Fields**:
  - `predictions: List[Prediction]` - Craft classification with confidence
  - `materials: List[MaterialPrediction]` - Material predictions
  - `techniques: List[TechniquePrediction]` - Technique predictions
  - `region_candidates: List[RegionCandidate]` - Region predictions
- **Creation**: Consumed by MissionOrchestratorAgent
- **API Boundary**: Internal agent communication

### **RAGRetrieval** (`app/agents/schemas.py`)
- **Class Name**: RAGRetrieval
- **Fields**:
  - `retrievals: List[Retrieval]` - Retrieved documents with similarity scores
  - `retrieval_quality: RetrievalQuality` - Quality assessment metrics
  - `downstream_instructions: DownstreamInstructions` - LLM guidance
- **Creation**: Consumed by StoryGenerationAgent
- **API Boundary**: Internal agent communication

## SECTION 7 — External Services & APIs

### **Google Cloud AI Platform**
- **Service Name**: Google Generative AI (Gemini)
- **Used For**: Text and vision generation via Gemini models
- **Files Making Calls**: `app/llm_backends/gemini_backend.py`
- **Credentials Needed**: `GEMINI_API_KEY` environment variable
- **Call Structure**: 
  - **Endpoint**: GenerativeModel.generate_content()
  - **Method**: POST to Google AI API
  - **Payload**: Content parts (text + image bytes with MIME type)
- **Response Structure**: GenerativeModel response with text, candidates, metadata
- **Configuration**: Model name via `GENAI_TEXT_MODEL` and `GENAI_VISION_MODEL` env vars

### **Supabase**
- **Service Name**: Supabase (PostgreSQL + Storage)
- **Used For**: Database operations and file storage
- **Files Making Calls**: `app/core/supabase.py`, `app/services/mission_service.py`
- **Credentials Needed**: `SUPABASE_URL`, `SUPABASE_ANON_KEY` environment variables
- **Call Structure**:
  - **Database**: Table operations via supabase.table("missions").select()/insert()/update()
  - **Storage**: File operations via supabase.storage.from_("missions").upload()/get_public_url()
- **Response Structure**: JSON responses with data/error properties
- **Configuration**: Direct URL and key configuration

### **ChromaDB**
- **Service Name**: ChromaDB (Vector Database)
- **Used For**: Semantic search and document retrieval
- **Files Making Calls**: `app/agents/vector_store.py`, `app/agents/rag_retriever_agent.py`
- **Credentials Needed**: None (local file-based database)
- **Call Structure**:
  - **Database**: Local ChromaDB client operations
  - **Storage**: Document collections with embeddings
- **Response Structure**: Query results with similarity scores and document metadata

## SECTION 8 — RAG Pipeline

### **Knowledge Base Contents**
- **Source**: Curated heritage database with tiered source ranking
- **Structure**: Documents with craft information, cultural context, historical significance
- **Construction**: Built from authoritative sources on Indian handicrafts
- **Storage**: ChromaDB vector store with sentence-transformer embeddings

### **Query Formation**
- **Method**: Semantic similarity search using sentence-transformer embeddings
- **Input**: Image classification results + craft identity from vision agent
- **Query Processing**: 
  - **Embedding Generation**: Sentences converted to vector representations
  - **Similarity Search**: Cosine similarity in ChromaDB
  - **Result Ranking**: By similarity score and source tier (GI Registry > Museum > Community > Wikipedia)

### **Retrieval Method**
- **Primary**: Semantic similarity search with k=5 results
- **Fallback**: Fuzzy string matching if semantic search fails
- **Quality Assessment**: RetrievalQuality object with no_matches flag, avg_similarity, source tier distribution

### **Retrieval Validation**
- **Content Filtering**: Blocked content detection and flagging
- **Source Tier Ranking**: 1=GI Registry, 2=Museum, 3=Community, 4=Wikipedia
- **Citation Requirements**: Strict citation enforcement for downstream LLM usage

### **Content Injection**
- **Method**: Retrieved documents formatted into context prompt
- **Format**: Structured context with source IDs and confidence levels
- **Instructions**: DownstreamInstructions object with hedging requirements and allowed claim types

## SECTION 9 — Frontend Architecture

### **Framework and Libraries**
- **Framework**: React 18 with TypeScript
- **Build System**: Vite with PostCSS and TailwindCSS
- **State Management**: React Context (useContext) for global state
- **Key Libraries**: 
  - React Router DOM for navigation
  - Axios/Fetch for API calls
  - TailwindCSS for styling
  - Lucide React for icons

### **Page/Component Structure**
- **StudioContext**: Global state provider for mission data and navigation
- **DraftListingPage**: Main component for displaying and editing listing drafts
- **Navigation States**: 'complete', 'active', 'attention', 'default', 'locked'
- **Route Handling**: SPA routing with catch-all for client-side navigation

### **Backend Communication**
- **Method**: REST API calls via apiFetch utility
- **Endpoints**: 
  - `/api/missions` - List user missions
  - `/api/mission/{id}/status` - Get mission status and results
  - `/api/mission` - Create new missions
- **Authentication**: JWT-based with Supabase auth
- **Polling**: useEffect-based status checking for long-running operations

### **Field Name Mappings**
- **Backend to Frontend**:
  - `listing_draft.title.content` → UI title field
  - `listing_draft.description.content` → UI description field
  - `listing_draft.bullet_points` → UI bullet points array
  - `listing_draft.tags` → UI tags array
- **Edit Handling**: Frontend tracks changes and sends updates via write endpoints

## SECTION 10 — Validation & Quality Control

### **OutputValidator** (`app/agents/output_validator.py`)
- **Purpose**: 5-step validation pipeline for story generation
- **Checks**:
  1. **Length Validation**: Story length requirements
  2. **Forbidden Pattern Detection**: Years, health claims, prices, absolute claims
  3. **Named Entity Validation**: Entity extraction and verification
  4. **Citation Validation**: Citation marker presence and format
  5. **Confidence Alignment**: Confidence level verification
- **Failure Handling**: Returns boolean + error messages, no retry logic
- **Pipeline Position**: Post-story generation, pre-mission completion

### **Hallucination Firewall** (`app/agents/listing_content_assistant.py`)
- **Purpose**: Detect and prevent hallucinated deities/religious figures in listings
- **Method**: `_validate_grounding_alignment()` compares listing content against visual grounding data
- **High-Risk Entities**: 42 predefined entities (krishna, radha, shiva, ganesha, etc.)
- **Check Logic**: Pure string matching, no NLP libraries
- **Failure Action**: Regeneration with single retry, temperature lowered to 0.2
- **Pipeline Position**: Post-listing generation, pre-artifact saving

### **Structural Validation** (`app/agents/listing_content_assistant.py`)
- **Purpose**: Enforce exact structural requirements for listing content
- **Method**: `_validate_output()` checks draft JSON structure
- **Rules**:
  - **Bullet Count**: Exactly 5 bullet points required
  - **Tag Count**: 10-15 tags required
  - **Paragraph Count**: Exactly 5 paragraphs in description
  - **Field Validation**: Required fields present, no extra fields allowed
- **Failure Action**: Error logging only, does not block execution
- **Pipeline Position**: Post-generation, pre-return

### **Quality Metrics** (`app/agents/schemas.py`)
- **Vision Quality**: blur_score, brightness, warnings in QualityMetrics
- **Retrieval Quality**: avg_similarity, source tier distribution, coverage metrics
- **Confidence Scoring**: 0.0-1.0 range for predictions and claims

## SECTION 11 — Artifact & Storage Layer

### **Directory Structure**
- **Base Path**: `data/missions/{mission_id}/`
- **Agent Directories**: One subdirectory per agent (vision/, rag/, story/, listing/, etc.)
- **Naming Convention**: JSON files with descriptive names (vision_output.json, story_claims.json, etc.)

### **Artifact Types**
- **Vision**: Images (JPEG/PNG), JSON metadata, attention overlays
- **RAG**: JSON retrieval results, quality metrics
- **Story**: JSON claims, provenance metadata
- **Listing**: JSON draft content, validation reports
- **Market**: JSON market analysis, price ranges
- **Audio**: MP3 files for TTS output

### **Persistence Process**
- **Local Storage**: Immediate save to filesystem during processing
- **Cloud Upload**: Batch upload after mission completion via `mission_service.py:116-130`
- **URL Generation**: Public URLs generated via Supabase storage
- **Cleanup**: Disabled in production (`mission_service.py:140-147`)

### **Frontend Retrieval**
- **Method**: Direct URL access via `/data/` static mount
- **Caching**: Browser caching of static assets
- **Format**: JSON responses parsed by React components

## SECTION 12 — Configuration & Environment

### **Environment Variables** (`.env.example`)
- **GEMINI_API_KEY**: Google Generative AI API key
- **GROQ_API_KEY**: Groq API key  
- **SUPABASE_URL**: Supabase project URL
- **SUPABASE_ANON_KEY**: Supabase anonymous key
- **CRAFTCONNECT_DATA_DIR**: Data directory path (default: "data")

### **Model Configuration**
- **GENAI_TEXT_MODEL**: "gemini-flash-latest" (configurable)
- **GENAI_VISION_MODEL**: "gemini-flash-latest" (configurable)
- **LLM Router Order**: Groq → Gemini → Ollama → Mock (hardcoded)

### **Retry Policies**
- **BaseAgent**: max_attempts=3, exponential backoff, 60s cooldown
- **LLM Router**: 60-second backend cooldown after failure
- **Component Level**: 2 attempts per generation component

### **Feature Flags**
- **USE_FUSED_DATA**: True in ListingContentAssistant (enables multi-call generation)
- **Cleanup Disabled**: `mission_service.py:140-147` (debugging preservation)

### **Hardcoded Values**
- **Backend Cooldown**: 60 seconds (llm_router.py:20)
- **Vector Store**: Local ChromaDB path
- **Max Tokens**: Varies by component (50-800)

## SECTION 13 — Known Issues, TODOs, and Fragile Points

### **TODO Comments Found**
- **app/routers/studio_read.py:110**: "Add explicit mission_id to interview_sessions table in future schema update"
- **app/agents/qa_agent.py:150**: "TODO: Stubbed - pending integration" (screenshots_uri)
- **legacy/app/helpers/sqlite_community.py:121**: "TODO: load comments if needed" (comments array)

### **FIXME Comments Found**
- **None found in codebase search**

### **HACK Comments Found**
- **tests/stress_tests/test_feature_execution.py:108-109**: Monkeypatching LLMRouter for testing
- **legacy/app/helpers/pricing_helper.py:4-18**: "Robust pricing helper (demo/hackathon-ready)"

### **NotImplementedError Raises**
- **None found in codebase search**

### **Bare Except Clauses**
- **app/main.py:363**: `except Exception as e:` (generic exception handling)
- **app/services/mission_service.py:40, 54, 88, 111, 137**: Multiple bare except clauses
- **app/llm_backends/llm_router.py:363**: `except Exception as e:` in fallback chain

### **Hardcoded Placeholder Values**
- **Mock Backend**: Returns deterministic test responses
- **Default Tags**: Fixed fallback list in listing generation
- **Sample Prices**: Hardcoded ranges in market intelligence

### **Commented-Out Code Blocks**
- **None found in active codebase**

## SECTION 14 — What Is Currently Working vs In Progress

### **Fully Implemented & Stable**
- **Mission Orchestration**: Complete pipeline from image upload to mission report
- **Vision Classification**: ViT-based craft classification with confidence scores
- **RAG Retrieval**: Semantic search with tiered source ranking
- **Story Generation**: Citation-enforced narratives with hallucination prevention
- **Listing Generation**: Multi-call deterministic generation with structural validation
- **Authentication**: JWT-based user authentication with Supabase
- **Frontend**: React application with mission status polling and editing

### **Partially Implemented**
- **Interview System**: Voice interview functionality exists but integration incomplete
- **HITL Review**: Human-in-the-loop review queue implemented but UI integration pending
- **Market Intelligence**: Price analysis implemented but limited data sources
- **Visual Grounding**: Agent exists but integration with main pipeline incomplete

### **Stubbed/Mocked Components**
- **QA Screenshots**: qa_agent.py references screenshots but generation not implemented
- **Export Packaging**: Bundle creation exists but format may need updates
- **Advanced Features**: Some agents have placeholder logic for demo/hackathon purposes

### **Test Coverage**
- **Comprehensive**: Test suite covers major workflows but integration tests limited
- **Stress Tests**: Performance and concurrency testing exists
- **Demo Scripts**: Multiple demo and CLI tools available

### **Production Readiness Gaps**
- **Async Processing**: No Celery/Redis queues for high concurrency
- **Rate Limiting**: No API throttling implemented
- **Observability**: No Prometheus metrics or OpenTelemetry tracing
- **Database**: Using local SQLite/ChromaDB, not managed PostgreSQL
- **Websockets**: No real-time progress updates
- **Authentication**: Basic JWT only, no role-based permissions
