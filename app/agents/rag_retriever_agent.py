"""
RAGRetrieverAgent - Heritage Knowledge Graph retrieval (Phase 9)

Queries the curated Heritage KG using metadata-first filtering, semantic search,
and source-tier re-ranking. Enforces strict safety and confidence thresholds.
"""

import logging
import json
import uuid
from typing import Dict, Any, List, Tuple, Optional

from app.agents.base_agent import BaseAgent
from app.agents.schemas import get_current_timestamp
from app.agents.vector_store import get_vector_store
from app.knowledge.loader import KnowledgeLoader

logger = logging.getLogger(__name__)


class RAGRetrieverAgent(BaseAgent):
    """
    RAGRetrieverAgent - Retrieve heritage knowledge passages (Phase 9).
    """

    AGENT_NAME = "RAGRetrieverAgent"
    AGENT_VERSION = "v1.1"  # Phase 9

    def __init__(self, **kwargs):
        from pathlib import Path
        super().__init__(**kwargs)

        self.vector_store = None
        self.enabled = True

        try:
            self.vector_store = get_vector_store()
            if self.vector_store is None:
                raise RuntimeError(
                    "get_vector_store() returned None"
                )
            self._ensure_knowledge_loaded()
            self.logger.info(
                f"{self.AGENT_NAME} initialized "
                f"(Phase 9)"
            )
        except Exception as e:
            self.logger.warning(
                f"ChromaDB first attempt failed: "
                f"{e}. Attempting auto-recovery..."
            )
            try:
                chroma_path = Path("data/chroma_db")
                should_reset = any(
                    marker in str(e).lower()
                    for marker in ["corrupt", "malformed", "sqlite", "database disk image is malformed"]
                )
                if should_reset and chroma_path.exists():
                    import shutil
                    shutil.rmtree(chroma_path)
                    self.logger.info(
                        "Deleted corrupted ChromaDB. "
                        "Retrying initialization..."
                    )
                elif not should_reset:
                    self.logger.warning(
                        "Skipping ChromaDB deletion because the failure does not look like on-disk corruption."
                    )
                self.vector_store = get_vector_store()
                if self.vector_store is None:
                    raise RuntimeError(
                        "get_vector_store() returned "
                        "None after recovery"
                    )
                self._ensure_knowledge_loaded()
                self.logger.info(
                    f"{self.AGENT_NAME} initialized "
                    f"after auto-recovery (Phase 9)"
                )
            except Exception as recovery_error:
                self.enabled = False
                self.vector_store = None
                self.logger.exception(
                    "ChromaDB auto-recovery failed"
                )

    # ---------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------

    def _ensure_knowledge_loaded(self):
        """Ensure vector store is populated from production Knowledge Base"""

        if self.vector_store is None:
            raise RuntimeError("Vector store not available")

        collection = getattr(self.vector_store, "collection", None)
        if collection is None:
            raise RuntimeError("Vector store collection missing")

        try:
            count = collection.count()
        except Exception as e:
            raise RuntimeError(f"Failed to count vector store collection: {e}")

        if count == 0:
            self.logger.info(
                "Vector store empty. Loading production knowledge base..."
            )
            loader = KnowledgeLoader()
            chunks = loader.load_and_chunk()
            self.vector_store.add_documents(
                chunks, source="production_kg"
            )

    # ---------------------------------------------------------------------
    # Agent metadata
    # ---------------------------------------------------------------------

    def get_agent_name(self) -> str:
        return self.AGENT_NAME

    def get_agent_version(self) -> str:
        return self.AGENT_VERSION

    # ---------------------------------------------------------------------
    # Main execution
    # ---------------------------------------------------------------------

    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute RAG retrieval (Phase 9) - Async.
        """

        if not self.enabled or self.vector_store is None:
            self.logger.warning(
                "RAGRetrieverAgent disabled â€” skipping retrieval"
            )
            return {
                "rag_retrieval_uri": None,
                "num_retrievals": 0,
                "no_matches": True,
                "top_similarity": 0.0,
                "decision": "SKIPPED",
            }

        mission_id = inputs["mission_id"]
        image_id = inputs["image_id"]

        classifier_output = inputs.get("craft_classifier_output", {})
        predicted_class = classifier_output.get(
            "predicted_class", "UNKNOWN"
        )

        # Extract craft name from enum (e.g., "CraftClass.PICHWAI" -> "PICHWAI")
        if "." in str(predicted_class):
            craft_name = str(predicted_class).split(".")[-1]
        else:
            craft_name = str(predicted_class)
        
        self.logger.info(
            f"Retrieving knowledge for class: {predicted_class} (craft_name: {craft_name})"
        )

        # --------------------------------------------------
        # Query construction
        # --------------------------------------------------

        # Extract confirmed facts if available
        confirmed_facts = inputs.get("confirmed_facts")
        visual_enrichment = ""

        if confirmed_facts:
            confirmed_present = confirmed_facts.get(
                "confirmed_present", []
            )
            visible_chars = confirmed_facts.get(
                "visible_characters", []
            )
            confirmed_style = confirmed_facts.get(
                "confirmed_style", ""
            )
            
            # Build visual enrichment string
            all_visual_terms = []
            if confirmed_present:
                all_visual_terms.extend(
                    confirmed_present[:8]
                )
            if visible_chars:
                all_visual_terms.extend(
                    visible_chars[:3]
                )
            if confirmed_style:
                all_visual_terms.append(confirmed_style)
            
            if all_visual_terms:
                visual_enrichment = (
                    " ".join(all_visual_terms)
                )

        if predicted_class != "UNKNOWN":
            style_phrase = (
                craft_name.replace("_", " ").title()
            )
            if visual_enrichment:
                query_text = (
                    f"{style_phrase}: "
                    f"{visual_enrichment} "
                    f"traditional art form origin "
                    f"technique materials visual "
                    f"characteristics iconography "
                    f"sacred vocabulary symbols "
                    f"devotional significance"
                )
            else:
                query_text = (
                    f"{style_phrase}: "
                    f"Traditional art form origin "
                    f"technique materials visual "
                    f"characteristics iconography "
                    f"sacred vocabulary symbols "
                    f"devotional significance"
                )
        else:
            if visual_enrichment:
                query_text = (
                    f"{visual_enrichment} traditional "
                    f"painting style origin technique "
                    f"materials visual characteristics"
                )
            else:
                query_text = (
                    "Traditional painting style origin "
                    "technique materials visual "
                    "characteristics"
                )

        self.logger.info(
            f"[RAG] Query built: {query_text[:100]}..."
        )

        # --------------------------------------------------
        # Vector retrieval
        # --------------------------------------------------

        candidates = self.vector_store.query(
            query_text=query_text,
            k=25,
            min_similarity=0.0,
            metadata_filter={
                "style_name": craft_name
            }
            if craft_name != "UNKNOWN"
            else None,
        )

        final_claims, blocked_info = self._process_candidates(
            candidates, query_text
        )

        retrieval_result = self._construct_retrieval_bundle(
            mission_id,
            image_id,
            predicted_class,
            final_claims,
            blocked_info,
        )

        rag_uri = self.create_artifact(
            mission_id=mission_id,
            artifact_name="rag_retrieval.json",
            data=retrieval_result,
            validate=False,
        )

        return {
            "rag_retrieval_uri": str(rag_uri),
            "num_retrievals": len(final_claims),
            "no_matches": retrieval_result["retrieval_quality"][
                "no_matches"
            ],
            "top_similarity": candidates[0]["similarity"]
            if candidates
            else 0.0,
            "decision": "BLOCKED"
            if retrieval_result["retrieval_quality"][
                "blocked_content_detected"
            ]
            else "SUCCESS",
        }

    # ---------------------------------------------------------------------
    # Phase 9 processing logic
    # ---------------------------------------------------------------------

    def _process_candidates(
        self, candidates: List[Dict], query: str
    ) -> Tuple[List[Dict], Optional[Dict]]:
        """Apply Phase 9 scoring, filtering, and blocking rules"""

        processed = []
        blocked_info = None

        for cand in candidates:
            meta = cand.get("metadata", {})
            relevance = float(cand.get("similarity", 0.0))

            if not meta.get("allowed_for_generation", True):
                if relevance > 0.70 and blocked_info is None:
                    blocked_info = {
                        "reason": meta.get(
                            "disallowed_reason",
                            "Content disallowed by policy",
                        ),
                        "claim_id": meta.get("chunk_id"),
                        "text": cand.get("text_snippet"),
                    }
                continue

            confidence = float(
                meta.get("aggregate_confidence", 0.0)
            )
            if confidence < 0.75:
                continue

            boost = 1.0

            if meta.get("cross_validated"):
                boost += 0.15

            has_tier_1 = False
            try:
                sources = json.loads(
                    meta.get("sources_json", "[]")
                )
                has_tier_1 = any(
                    s.get("tier") == 1 for s in sources
                )
            except Exception:
                pass

            if has_tier_1:
                boost *= 1.05

            cand["final_score"] = relevance * boost
            processed.append(cand)

        processed.sort(
            key=lambda x: x["final_score"], reverse=True
        )
        return processed[:5], blocked_info

    # ---------------------------------------------------------------------
    # Output construction
    # ---------------------------------------------------------------------

    def _construct_retrieval_bundle(
        self,
        mission_id,
        image_id,
        predicted_class,
        claims,
        blocked_info=None,
    ):
        """Build standardized Phase 9 RAG output"""

        no_matches = len(claims) == 0

        retrievals = []
        attributions = []

        for c in claims:
            meta = c.get("metadata", {})
            sources = []

            try:
                sources = json.loads(
                    meta.get("sources_json", "[]")
                )
            except Exception:
                pass

            best_tier = (
                min([s.get("tier", 3) for s in sources])
                if sources
                else 3
            )

            retrievals.append(
                {
                    "source_id": meta.get("chunk_id", "unknown"),
                    "text_snippet": c.get("text_snippet", ""),
                    "similarity": c.get("similarity", 0.0),
                    "url": sources[0].get("url")
                    if sources
                    else None,
                    "source_tier": best_tier,
                    "craft_class": predicted_class,
                    "metadata": meta,
                }
            )

            attributions.extend(sources)

        max_conf = (
            claims[0]
            .get("metadata", {})
            .get("aggregate_confidence", 0.0)
            if claims
            else 0.0
        )

        conf_level = (
            "HIGH"
            if max_conf >= 0.85
            else "MEDIUM"
            if max_conf >= 0.75
            else "LOW"
        )

        return {
            "query_id": str(uuid.uuid4()),
            "mission_id": mission_id,
            "image_id": image_id,
            "craft_identity": {
                "predicted_class": predicted_class,
                "confidence_score": 0.0,
            },
            "retrievals": retrievals,
            "k": 5,
            "retrieval_quality": {
                "no_matches": no_matches,
                "avg_similarity": (
                    sum(
                        c.get("similarity", 0)
                        for c in claims
                    )
                    / len(claims)
                    if claims
                    else 0.0
                ),
                "blocked_content_detected": blocked_info
                is not None,
                "blocked_reason": blocked_info["reason"]
                if blocked_info
                else None,
                "blocked_claim_id": blocked_info["claim_id"]
                if blocked_info
                else None,
                "sources_used_count": len(attributions),
            },
            "downstream_instructions": {
                "confidence_level": conf_level,
                "hedging_required": conf_level != "HIGH",
                "allowed_claim_types": [
                    "origin",
                    "technique",
                    "material",
                    "visual",
                    "cultural",
                    "general_description",
                ],
                "disallowed_claim_types": [
                    "speculation",
                    "market_value",
                    "health_benefits",
                ],
                "citation_required": True,
            },
            "suggested_expansion_keywords": [],
            "source_attribution": attributions[:5],
            "primary_claims": [
                {
                    "text": c.get("text_snippet"),
                    "id": c.get("metadata", {}).get("chunk_id"),
                    "confidence": c.get("metadata", {}).get(
                        "aggregate_confidence"
                    ),
                    "type": c.get("metadata", {}).get("claim_type"),
                }
                for c in claims
            ],
            "created_at": get_current_timestamp(),
            "agent_version": self.AGENT_VERSION,
        }
