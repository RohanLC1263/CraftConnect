"""
ChromaDB Vector Store for Heritage Knowledge Graph

Free, local vector database for RAG retrieval.
No API costs, runs entirely offline.
"""

import logging
import json
import os
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class ChromaVectorStore:
    """
    Vector store using ChromaDB (free, local).
    
    Stores heritage knowledge passages with embeddings for semantic search.
    """
    
    def __init__(
        self,
        collection_name: str = "heritage_knowledge",
        persist_directory: str = "data/chroma_db"
    ):
        self.collection_name = collection_name
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        
        self.client = None
        self.collection = None
        self._init_chroma()
    
    def _init_chroma(self):
        """Initialize ChromaDB client"""
        try:
            import chromadb
            from chromadb.config import Settings
            
            self.client = chromadb.Client(Settings(
                persist_directory=str(self.persist_directory),
                anonymized_telemetry=False
            ))
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "Heritage craft knowledge base"}
            )
            
            logger.info(f"ChromaDB initialized: {self.collection.count()} documents")
            
        except ImportError:
            logger.warning(
                "ChromaDB not installed. Install with: pip install chromadb\n"
                "Falling back to fuzzy matching."
            )
            self.client = None
            self.collection = None
    
    def add_documents(
        self,
        documents: List[Dict[str, Any]],
        source: str = "heritage_db"
    ):
        """
        Add documents to vector store.
        
        Args:
            documents: List of dicts with 'id', 'text', 'metadata'
            source: Source identifier
        """
        if not self.collection:
            logger.warning("ChromaDB not available, skipping document addition")
            return

        if not documents:
            logger.info("No documents provided for ingestion; skipping")
            return
        
        ids = []
        texts = []
        metadatas = []
        
        for doc in documents:
            ids.append(doc.get("id", f"{source}_{len(ids)}"))
            texts.append(doc["text"])
            # Sanitize metadata to remove None values (ChromaDB requirement)
            raw_metadata = {
                "source": source,
                **doc.get("metadata", {})
            }
            cleaned_metadata = {
                k: (v if v is not None else "") 
                for k, v in raw_metadata.items()
            }
            metadatas.append(cleaned_metadata)
        
        self.collection.add(
            ids=ids,
            documents=texts,
            metadatas=metadatas
        )
        
        logger.info(f"Added {len(documents)} documents to ChromaDB")
    
    def query(
        self,
        query_text: str,
        k: int = 5,
        min_similarity: float = 0.45,
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Query vector store for similar documents.
        
        Args:
            query_text: Search query
            k: Number of results
            min_similarity: Minimum similarity threshold
            metadata_filter: Optional metadata filters (e.g., {"craft_class": "MADHUBANI"})
        
        Returns:
            List of dicts with 'source_id', 'text_snippet', 'similarity', 'url', 'metadata'
        """
        if not self.collection:
            logger.warning("ChromaDB not available, returning empty results")
            return []
        
        # Build query parameters
        query_params = {
            "query_texts": [query_text],
            "n_results": k
        }
        
        # Add metadata filter if provided
        if metadata_filter:
            query_params["where"] = metadata_filter
        
        results = self.collection.query(**query_params)
        
        retrievals = []
        
        if results and results["ids"] and results["ids"][0]:
            for idx, doc_id in enumerate(results["ids"][0]):
                distance = results["distances"][0][idx] if results.get("distances") else 0.5
                # Convert distance to similarity (0-1 scale, higher is better)
                # Chroma distances are not guaranteed to be bounded to [0, 1].
                # Using 1/(1+d) keeps similarity stable and avoids clamping artifacts.
                try:
                    d = float(distance)
                except Exception:
                    d = 0.5
                if d < 0:
                    d = 0.0
                similarity = 1.0 / (1.0 + d)
                
                if similarity >= min_similarity:
                    metadata = results["metadatas"][0][idx] if results.get("metadatas") else {}
                    document = results["documents"][0][idx] if results.get("documents") else ""
                    
                    retrievals.append({
                        "source_id": doc_id,
                        "text_snippet": document,
                        "similarity": float(similarity),
                        "url": metadata.get("url"),
                        "metadata": metadata
                    })
        
        return retrievals
    
    def load_from_json(self, json_path: str):
        """Load heritage database from JSON file"""
        
        if not Path(json_path).exists():
            logger.warning(f"Heritage DB not found: {json_path}")
            return
        
        with open(json_path, "r", encoding="utf-8") as f:
            heritage_db = json.load(f)
        
        documents = []
        
        # Handle new schema with "crafts" list
        craft_list = heritage_db.get("crafts", [])
        
        if isinstance(craft_list, list):
            for craft_data in craft_list:
                craft_name = craft_data.get("craft_name", "Unknown")
                category = craft_data.get("subcategory", "craft")
                craft_id = craft_data.get("craft_id", f"craft_{len(documents)}")
                
                # Build passage
                passage = self._build_passage_from_craft(craft_name, craft_data, category)
                
                # Extract origin info
                origin = craft_data.get("origin", {})
                if isinstance(origin, dict):
                    region = origin.get("state", "")
                else:
                    region = ""
                
                documents.append({
                    "id": craft_id,
                    "text": passage,
                    "metadata": {
                        "category": category,
                        "craft_name": craft_name,
                        "region": region,
                        "url": craft_data.get("reference_url") or "",
                        "craft_class": craft_name.upper().replace(" ", "_")  # Attempt to map to craft_class
                    }
                })
        
        self.add_documents(documents, source="heritage_db")
        logger.info(f"Loaded {len(documents)} heritage passages into ChromaDB")
    
    def _build_passage_from_craft(self, craft_name: str, craft_data: dict, category: str) -> str:
        """Build a text passage from craft data"""
        parts = []
        
        # Name and category
        parts.append(f"{craft_name} is a traditional {category}.")
        
        # Region/Origin
        if "origin" in craft_data:
            origin = craft_data["origin"]
            if isinstance(origin, dict):
                state = origin.get("state", "")
                if state:
                    parts.append(f"It originates from {state}.")
        
        # Materials
        if "materials" in craft_data:
            materials = craft_data["materials"]
            if isinstance(materials, list) and materials:
                parts.append(f"Traditional materials include {', '.join(materials[:3])}.")
        
        # Techniques
        if "techniques" in craft_data:
            techniques = craft_data["techniques"]
            if isinstance(techniques, list) and techniques:
                parts.append(f"Common techniques: {', '.join(techniques[:2])}.")
        
        # Cultural significance
        if "cultural_significance" in craft_data:
            parts.append(craft_data["cultural_significance"])
        
        return " ".join(parts)


# Global instance
_vector_store: Optional[ChromaVectorStore] = None


def get_vector_store() -> ChromaVectorStore:
    """Get global vector store instance"""
    global _vector_store
    if _vector_store is None:
        _vector_store = ChromaVectorStore()
    return _vector_store
