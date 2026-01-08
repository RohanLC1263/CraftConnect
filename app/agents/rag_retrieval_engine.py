"""
RAG Retrieval Engine - Phase 5B Implementation

Implements metadata-first filtering, semantic search, source-tier re-ranking,
and failure handling as specified in Phase 5 design.

Integrates with CraftClassifierAgent output for craft-specific retrieval.
"""

import logging
from typing import Dict, Any, List, Optional
from pathlib import Path

from app.agents.schemas import (
    Retrieval, RAGRetrieval, RetrievalQuality, DownstreamInstructions,
    get_current_timestamp
)

logger = logging.getLogger(__name__)


# Source tier definitions (from Phase 5 design)
SOURCE_TIERS = {
    "GI_REGISTRY": 1,
    "MUSEUM": 2,
    "ACADEMIC": 2,
    "GOVERNMENT": 1,
    "COMMUNITY": 3,
    "WIKIPEDIA": 4,
    "UNKNOWN": 3
}

# Craft class mapping (7 canonical classes from CraftClassifierAgent)
CANONICAL_CRAFT_CLASSES = {
    "GOND", "KALIGHAT", "KANGRA", "KERALA_MURAL",
    "MADHUBANI", "PICHWAI", "WARLI", "UNKNOWN"
}


class RAGRetrievalEngine:
    """
    Phase 5B RAG Retrieval Engine
    
    Implements:
    - Metadata-first filtering by craft_class
    - Semantic search using ChromaDB
    - Source-tier re-ranking
    - Failure handling and fallback signaling
    """
    
    SIMILARITY_THRESHOLD = 0.45
    VERSION = "v1.0"
    
    def __init__(self, vector_store=None, heritage_db_path: str = "app/data/heritage_database.json"):
        """
        Initialize retrieval engine
        
        Args:
            vector_store: ChromaVectorStore instance (optional, will create if None)
            heritage_db_path: Path to heritage database JSON
        """
        self.heritage_db_path = Path(heritage_db_path)
        
        # Initialize vector store
        if vector_store is None:
            from app.agents.vector_store import get_vector_store
            self.vector_store = get_vector_store()
        else:
            self.vector_store = vector_store
        
        # Load heritage DB for fallback fuzzy matching
        self.heritage_db = self._load_heritage_db()
        
        logger.info(f"RAGRetrievalEngine initialized (v{self.VERSION})")
    
    def _load_heritage_db(self) -> Dict[str, Any]:
        """Load heritage database from JSON"""
        if not self.heritage_db_path.exists():
            logger.warning(f"Heritage DB not found: {self.heritage_db_path}")
            return {}
        
        try:
            import json
            with open(self.heritage_db_path, "r", encoding="utf-8") as f:
                db = json.load(f)
            logger.info(f"Loaded heritage DB")
            return db
        except Exception as e:
            logger.error(f"Failed to load heritage DB: {e}")
            return {}
    
    def retrieve(
        self,
        craft_classifier_output: Dict[str, Any],
        image_id: str,
        mission_id: str,
        k: int = 5
    ) -> RAGRetrieval:
        """
        Main retrieval method - implements Phase 5B design
        
        Args:
            craft_classifier_output: Output from CraftClassifierAgent
            image_id: Image identifier
            mission_id: Mission identifier
            k: Number of retrievals to return
        
        Returns:
            RAGRetrieval artifact with enhanced metadata
        """
        query_id = f"q_{mission_id}_{image_id}"
        
        # Extract craft identity
        predicted_class = craft_classifier_output.get("predicted_class", "UNKNOWN")
        confidence_score = craft_classifier_output.get("confidence_score", 0.0)
        decision_type = craft_classifier_output.get("decision_type", "REQUIRE_USER_CONFIRMATION")
        top_k_alternatives = craft_classifier_output.get("top_k_alternatives", [])
        
        craft_identity = {
            "predicted_class": predicted_class,
            "confidence": confidence_score,
            "decision_type": decision_type
        }
        
        logger.info(f"Retrieving for craft: {predicted_class} (confidence: {confidence_score:.2f})")
        
        # Stage 1: Metadata-first filtering + Semantic search
        retrievals = self._hybrid_retrieval(
            predicted_class=predicted_class,
            top_k_alternatives=top_k_alternatives,
            confidence_score=confidence_score,
            k=k * 2  # Retrieve more for re-ranking
        )
        
        # Stage 2: Re-ranking by source tier
        retrievals = self._rerank_by_source_tier(retrievals)
        
        # Stage 3: Select top K
        retrievals = retrievals[:k]
        
        # Calculate retrieval quality metrics
        retrieval_quality = self._calculate_quality_metrics(retrievals)
        
        # Generate downstream instructions
        downstream_instructions = self._generate_downstream_instructions(
            retrievals=retrievals,
            confidence_score=confidence_score,
            decision_type=decision_type
        )
        
        # Suggest expansion keywords if needed
        suggested_keywords = []
        if retrieval_quality.no_matches:
            suggested_keywords = self._suggest_expansion_keywords(predicted_class)
        
        # Build RAGRetrieval artifact
        rag_retrieval = RAGRetrieval(
            query_id=query_id,
            image_id=image_id,
            craft_identity=craft_identity,
            retrievals=[Retrieval(**r) for r in retrievals],
            k=k,
            retrieval_quality=retrieval_quality,
            downstream_instructions=downstream_instructions,
            suggested_expansion_keywords=suggested_keywords,
            created_at=get_current_timestamp(),
            agent_version=self.VERSION
        )
        
        return rag_retrieval
    
    def _hybrid_retrieval(
        self,
        predicted_class: str,
        top_k_alternatives: List[Dict[str, Any]],
        confidence_score: float,
        k: int
    ) -> List[Dict[str, Any]]:
        """
        Hybrid retrieval: metadata filtering + semantic search
        
        Implements Phase 5 design:
        1. Primary filter: craft_class == predicted_class
        2. Secondary filter: craft_class IN top_k_alternatives (if <3 results)
        3. Tertiary filter: No craft_class filter (if still <3 results)
        """
        all_retrievals = []
        
        # Build query text
        query_text = f"{predicted_class} traditional craft"
        
        # Try vector search if available
        if self.vector_store and self.vector_store.collection:
            # Stage 1: Primary filter (exact craft match)
            try:
                primary_results = self.vector_store.query(
                    query_text=query_text,
                    k=k,
                    min_similarity=self.SIMILARITY_THRESHOLD,
                    metadata_filter={"craft_class": predicted_class}
                )
                all_retrievals.extend(primary_results)
                logger.info(f"Primary filter: {len(primary_results)} results")
            except Exception as e:
                logger.warning(f"Primary filter failed: {e}")
            
            # Stage 2: Secondary filter (alternative crafts) if needed
            if len(all_retrievals) < 3 and top_k_alternatives:
                for alt in top_k_alternatives[:2]:  # Top 2 alternatives
                    alt_class = alt.get("class", "")
                    if alt_class and alt_class != predicted_class:
                        try:
                            alt_results = self.vector_store.query(
                                query_text=query_text,
                                k=k // 2,
                                min_similarity=self.SIMILARITY_THRESHOLD,
                                metadata_filter={"craft_class": alt_class}
                            )
                            all_retrievals.extend(alt_results)
                            logger.info(f"Secondary filter ({alt_class}): {len(alt_results)} results")
                        except Exception as e:
                            logger.warning(f"Secondary filter failed for {alt_class}: {e}")
            
            # Stage 3: Tertiary filter (no craft filter) if still needed
            if len(all_retrievals) < 3:
                try:
                    tertiary_results = self.vector_store.query(
                        query_text=query_text,
                        k=k,
                        min_similarity=self.SIMILARITY_THRESHOLD
                    )
                    all_retrievals.extend(tertiary_results)
                    logger.info(f"Tertiary filter (no craft filter): {len(tertiary_results)} results")
                except Exception as e:
                    logger.warning(f"Tertiary filter failed: {e}")
        
        # Fallback to fuzzy matching if vector search unavailable or insufficient
        if len(all_retrievals) < 3:
            fuzzy_results = self._fuzzy_matching_fallback(predicted_class, k)
            all_retrievals.extend(fuzzy_results)
            logger.info(f"Fuzzy fallback: {len(fuzzy_results)} results")
        
        # Deduplicate by source_id
        seen = set()
        unique_retrievals = []
        for r in all_retrievals:
            if r["source_id"] not in seen:
                seen.add(r["source_id"])
                unique_retrievals.append(r)
        
        return unique_retrievals
    
    def _fuzzy_matching_fallback(self, predicted_class: str, k: int) -> List[Dict[str, Any]]:
        """Fallback fuzzy matching when vector search fails"""
        from rapidfuzz import fuzz
        
        if not self.heritage_db:
            return []
        
        scored_passages = []
        craft_list = self.heritage_db.get("crafts", [])
        
        query_lower = predicted_class.lower()
        
        for craft_data in craft_list:
            craft_name = craft_data.get("craft_name", "").lower()
            category = craft_data.get("subcategory", "").lower()
            craft_id = craft_data.get("craft_id", "unknown")
            
            # Calculate similarity
            name_score = fuzz.WRatio(query_lower, craft_name) / 100.0
            category_score = fuzz.WRatio(query_lower, category) / 100.0
            score = max(name_score, category_score)
            
            if score > 0.3:
                # Build passage
                passage = self._build_passage_from_craft_data(craft_data)
                
                scored_passages.append({
                    "source_id": craft_id,
                    "text_snippet": passage,
                    "similarity": score,
                    "url": craft_data.get("reference_url"),
                    "source_tier": 3,  # Community tier
                    "craft_class": predicted_class,
                    "metadata": {
                        "source_type": "heritage_db",
                        "craft_name": craft_data.get("craft_name", ""),
                        "region": craft_data.get("origin", {}).get("state", "")
                    }
                })
        
        scored_passages.sort(key=lambda x: x["similarity"], reverse=True)
        return scored_passages[:k]
    
    def _build_passage_from_craft_data(self, craft_data: Dict[str, Any]) -> str:
        """Build a text passage from craft data"""
        parts = []
        
        craft_name = craft_data.get("craft_name", "Unknown")
        category = craft_data.get("subcategory", "craft")
        
        parts.append(f"{craft_name} is a traditional {category}.")
        
        if "origin" in craft_data:
            origin = craft_data["origin"]
            if isinstance(origin, dict):
                state = origin.get("state", "")
                if state:
                    parts.append(f"It originates from {state}.")
        
        if "materials" in craft_data:
            materials = craft_data["materials"]
            if isinstance(materials, list) and materials:
                parts.append(f"Traditional materials include {', '.join(materials[:3])}.")
        
        if "cultural_significance" in craft_data:
            parts.append(craft_data["cultural_significance"])
        
        return " ".join(parts)
    
    def _rerank_by_source_tier(self, retrievals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Re-rank retrievals by source tier and similarity
        
        Scoring formula:
        - source_tier_weight: 0.4
        - similarity_weight: 0.3
        - craft_match_weight: 0.2
        - recency_weight: 0.1
        """
        for retrieval in retrievals:
            # Get source tier (default to 3 if not set)
            source_tier = retrieval.get("source_tier", 3)
            
            # Normalize tier score (1=best, 4=worst → 1.0 to 0.3)
            tier_score = {1: 1.0, 2: 0.8, 3: 0.6, 4: 0.3}.get(source_tier, 0.6)
            
            # Similarity score (already 0-1)
            similarity = retrieval.get("similarity", 0.5)
            
            # Craft match score (placeholder - would need craft_class in metadata)
            craft_match_score = 1.0  # Assume match for now
            
            # Recency score (placeholder - would need timestamp in metadata)
            recency_score = 0.8  # Default to recent-ish
            
            # Calculate final score
            final_score = (
                0.4 * tier_score +
                0.3 * similarity +
                0.2 * craft_match_score +
                0.1 * recency_score
            )
            
            retrieval["_rerank_score"] = final_score
        
        # Sort by rerank score
        retrievals.sort(key=lambda x: x.get("_rerank_score", 0.0), reverse=True)
        
        # Remove temporary score field
        for r in retrievals:
            r.pop("_rerank_score", None)
        
        return retrievals
    
    def _calculate_quality_metrics(self, retrievals: List[Dict[str, Any]]) -> RetrievalQuality:
        """Calculate retrieval quality metrics"""
        if not retrievals:
            return RetrievalQuality(
                no_matches=True,
                avg_similarity=0.0,
                source_tier_distribution={},
                coverage=[]
            )
        
        # Check if no strong matches
        top_similarity = retrievals[0].get("similarity", 0.0) if retrievals else 0.0
        no_matches = top_similarity < self.SIMILARITY_THRESHOLD
        
        # Calculate average similarity
        avg_similarity = sum(r.get("similarity", 0.0) for r in retrievals) / len(retrievals)
        
        # Source tier distribution
        tier_dist = {}
        for r in retrievals:
            tier = r.get("source_tier", 3)
            tier_key = f"tier_{tier}"
            tier_dist[tier_key] = tier_dist.get(tier_key, 0) + 1
        
        # Coverage (what aspects are covered)
        coverage = ["craft_identity"]  # Always have craft identity
        # Could analyze text_snippet for materials, techniques, cultural_significance, etc.
        
        return RetrievalQuality(
            no_matches=no_matches,
            avg_similarity=avg_similarity,
            source_tier_distribution=tier_dist,
            coverage=coverage
        )
    
    def _generate_downstream_instructions(
        self,
        retrievals: List[Dict[str, Any]],
        confidence_score: float,
        decision_type: str
    ) -> DownstreamInstructions:
        """Generate instructions for downstream LLM"""
        
        # Determine confidence level
        if not retrievals or retrievals[0].get("similarity", 0.0) < self.SIMILARITY_THRESHOLD:
            confidence_level = "LOW"
        elif confidence_score >= 0.85 and retrievals[0].get("similarity", 0.0) >= 0.75:
            confidence_level = "HIGH"
        else:
            confidence_level = "MEDIUM"
        
        # Hedging required?
        hedging_required = (
            confidence_level == "LOW" or
            decision_type == "REQUIRE_USER_CONFIRMATION" or
            confidence_score < 0.70
        )
        
        # Allowed claim types (based on retrieval quality)
        allowed_claims = ["craft_name", "visual_description"]
        if confidence_level in ["HIGH", "MEDIUM"]:
            allowed_claims.extend(["materials", "techniques", "region"])
        if confidence_level == "HIGH":
            allowed_claims.extend(["cultural_significance", "traditional_uses"])
        
        # Disallowed claim types (always)
        disallowed_claims = [
            "specific_dates",
            "unverified_origin_myths",
            "artisan_names",
            "market_prices",
            "health_benefits"
        ]
        
        return DownstreamInstructions(
            confidence_level=confidence_level,
            hedging_required=hedging_required,
            allowed_claim_types=allowed_claims,
            disallowed_claim_types=disallowed_claims,
            citation_required=True
        )
    
    def _suggest_expansion_keywords(self, predicted_class: str) -> List[str]:
        """Suggest keywords for knowledge gap filling"""
        keywords = [predicted_class.lower()]
        
        # Add common variations
        class_variations = {
            "MADHUBANI": ["mithila painting", "bihar folk art"],
            "WARLI": ["warli art", "maharashtra tribal art"],
            "GOND": ["gond art", "madhya pradesh tribal art"],
            "KALIGHAT": ["kalighat painting", "bengal art"],
            "PICHWAI": ["pichwai painting", "rajasthan temple art"],
            "KERALA_MURAL": ["kerala mural", "south indian temple art"],
            "KANGRA": ["kangra painting", "himachal miniature"]
        }
        
        if predicted_class in class_variations:
            keywords.extend(class_variations[predicted_class])
        
        return keywords[:5]  # Limit to 5 keywords
