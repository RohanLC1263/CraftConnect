# CraftConnect: Indian Heritage Craft Analysis System

CraftConnect is an agentic AI system designed to analyze images of Indian handicrafts, retrieve cultural context via RAG, and generate factually grounded educational stories.

## Core Features
*   **Visual Classification**: Identifies 6 classes of Indian handicrafts using a custom Vision Transformer (ViT).
*   **RAG Knowledge Engine**: Retrieves authoritative context from a curated heritage database using tiered source ranking.
*   **Grounded Story Generation**: Produces culturally accurate narratives with strict citation requirements and hallucination prevention.
*   **Mission Orchestration**: Robust pipeline coordination with fail-safe handling and audit trails.

## System Architecture

The system is composed of four autonomous agents:
1.  **CraftClassifierAgent**: Analyzes visual features to predict craft identity.
2.  **RAGRetrieverAgent**: Fetches relevant knowledge using semantic search + fuzzy fallback.
3.  **StoryGenerationAgent**: Synthesizes verified narratives using a remote LLM (Ollama).
4.  **MissionOrchestratorAgent**: Coordinates the end-to-end mission, handling validation, timeouts, and report aggregation.

## Setup & Usage

### Prerequisites
*   Python 3.10+
*   Dependencies listed in `requirements.txt`

### Running a Mission
```python
from app.agents.mission_orchestrator import MissionOrchestratorAgent
from craft_classifier_agent.agent import CraftClassifierAgent
from app.agents.rag_retriever_agent import RAGRetrieverAgent
from app.agents.story_generation_agent import StoryGenerationAgent
from app.agents.packager_agent import PackagerAgent
from app.agents.auth_validator_agent import AuthValidatorAgent

# Initialize Dependencies
classifier = CraftClassifierAgent()
rag = RAGRetrieverAgent()
story = StoryGenerationAgent()
packager = PackagerAgent()
auth = AuthValidatorAgent()

# Initialize Orchestrator with Dependencies
orchestrator = MissionOrchestratorAgent(
    classifier_agent=classifier,
    rag_agent=rag,
    story_agent=story,
    packager_agent=packager,
    auth_validator_agent=auth
)

report = orchestrator.run_mission(
    mission_id="mission_001",
    image_path="path/to/craft_image.jpg"
)

print(f"Status: {report.status}")
print(f"Story: {report.story_text}")
```

## Production Readiness Roadmap

The following features are planned for future production-scale deployments but are **not** currently implemented:

*   **Authentication & Authorization**: JWT-based auth for API endpoints.
*   **Async Processing**: Celery/Redis queues for handling high-concurrency workloads.
*   **Rate Limiting**: API throttling to prevent abuse.
*   **Observability**: Prometheus metrics and OpenTelemetry tracing for deep system monitoring.
*   **Database**: Migration from local JSON/ChromaDB to a managed PostgreSQL + Vector DB solution.
*   **Websockets**: Real-time progress updates for long-running missions.

## Safety & Compliance
*   **Hallucination Prevention**: 5-step validation pipeline enforces factual grounding.
*   **Timeout Protection**: All agent operations are guarded by strict timeouts to prevent hangs.
*   **Audit Trails**: Every mission produces a standard JSON report with full execution logs.

## Quick Demo (Golden Path)

To see the system in action (offline mode), use the included CLI with our sample "Golden Path" images:

```bash
python scripts/craftconnect_cli.py analyze docs/golden_path/image_2_madhubani.jpg
```

**Output Preview:**
```text
🔮 CraftConnect Analysis
========================
Input: image_2_madhubani.jpg
Status: Initializing agents...

✅ Mission Status: SUCCESS
────────────────────────────────────────
🎨 Classification
   • Predicted: MADHUBANI
   • Confidence: 98.2%
   • Decision: AUTO_ACCEPT

📚 Knowledge Retrieval
   • Context fetched from Knowledge Graph

📖 Story Preview
   "Madhubani painting, originating from the Mithila region of Bihar...
   The art form is characterized by eye-catching geometrical patterns..."

📁 Report Artifact
   • Saved to: data/missions/cli_image_2_madhubani/mission_report.json
========================
```

[View the full Golden Path Walkthrough →](docs/GOLDEN_PATH.md)

## Code Review

This repository uses AI-assisted code review with CodeRabbit.
