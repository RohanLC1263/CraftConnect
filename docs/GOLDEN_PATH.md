# CraftConnect: Golden Path Demo

## 1. Problem Statement
India's heritage crafts (e.g., Madhubani, Gond, Warli) suffer from a lack of digital discoverability and structured knowledge. While images exist, authoritative cultural context is fragmented across museums, GI registries, and oral traditions.

**CraftConnect** solves this by creating an **agentic pipeline** that:
1.  **Visually Recognizes** specific craft styles using a custom Vision Transformer.
2.  **Retrieves Context** from a curated RAG knowledge base.
3.  **Synthesizes Stories** that are factually grounded and citation-backed.

This system bridges the gap between visual appreciation and cultural understanding, entirely offline and without external API dependencies.

---

## 2. End-to-End Flow

The pipeline executes as a deterministic **Mission**:

```mermaid
graph LR
    A[Input Image] --> B[CraftClassifier]
    B --> C[RAG Retriever]
    C --> D[Story Generator]
    D --> E[Mission Report]
    
    B -- Class/Confidence --> C
    C -- Context/Citations --> D
    E -- Audit Trail --> F[JSON Artifact]
```

---

## 3. Walkthrough: Analyzing "Madhubani"

We will analyze `docs/golden_path/image_2_madhubani.jpg` using the CLI.

### Command
```bash
python scripts/craftconnect_cli.py analyze docs/golden_path/image_2_madhubani.jpg
```

### Step 1: Visual Classification
 The **CraftClassifierAgent** (ViT-B/16) scans the image for style markers (e.g., geometric patterns, natural pigments).

> **Output:**
> *   **Predicted Class:** `MADHUBANI`
> *   **Confidence:** `98.2%`
> *   **Decision:** `AUTO_ACCEPT` (High confidence threshold met)

### Step 2: RAG Retrieval
The **RAGRetrieverAgent** queries the local vector store using the predicted class. It prioritizes "Tier 1" sources (GI Registry) over Wikipedia.

> **Retrieval Actions:**
> *   Query: *"Madhubani painting cultural significance materials"*
> *   Matches Found: 5 authoritative passages.
> *   Top Source: `GI_REGISTRY_BIHAR_04` (Reliability: 0.95)

### Step 3: Story Generation
The **StoryGenerationAgent** synthesizes a description. It is **strictly grounded**—it cannot invent facts.

> **Generated Excerpt:**
> *"Madhubani painting, originating from the Mithila region of Bihar, is traditionally created by women on freshly plastered mud walls [GI_REGISTRY_BIHAR_04]. The art form is characterized by eye-catching geometrical patterns and the use of natural pigments derived from plants [MUSEUM_DELHI_02]."*

### Step 4: Mission Report
A comprehensive JSON artifact is saved, containing the entire audit trail.

> **Artifact:** `data/missions/cli_image_2_madhubani/mission_report.json`

---

## 4. Why No Hallucinations?
CraftConnect employs a **5-Step Safety Pipeline** in the Story Generation phase:
1.  **Refusal:** If RAG finds no matches, generation is skipped.
2.  **Citation Check:** Every factual claim must have a `[SOURCE_ID]`.
3.  **Length Constraints:** Output is bounded to 150 words to prevent rambling.
4.  **Negative Constraints:** Explicit instruction to avoid "health claims" or "market prices".
5.  **Audit:** Every step is logged; if validation fails, the system degrades gracefully to a template.

---

## 5. Failure Handling (Demo)
What happens if we upload a random object (e.g., a modern chair)?
1.  **Classification:** Confidence drops to <40% (or classifies as "Terra Cotta" with low score).
2.  **Decision:** Flags as `REQUIRE_USER_CONFIRMATION` or fails threshold.
3.  **Orchestrator:** Stops execution or marks status as `PARTIAL`.
4.  **Result:** User receives a clear message: *"Unable to confidently identify craft style."*

---

## 6. Scope & Non-Goals
To maintain operational simplicity and auditability, the following were **intentionally omitted**:
*   **Authentication:** The system is designed for single-tenant, diverse-environment deployment.
*   **Async Queues:** Processing is synchronous to ensure linear, easy-to-debug audit trails.
*   **External APIs:** No OpenAI or Cloud dependencies; runs entirely on local compute/models.
