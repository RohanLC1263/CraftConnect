
import json
import os
import logging
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional

# Constants based on schema
RUNTIME_KNOWLEDGE_DIR = Path(os.getenv("CRAFTCONNECT_DATA_DIR", "data")) / "knowledge"
BUNDLED_KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge"
DB_FILE = RUNTIME_KNOWLEDGE_DIR / "heritage_database.json"
SCHEMA_FILE = RUNTIME_KNOWLEDGE_DIR / "rag_metadata_schema.json"

logger = logging.getLogger(__name__)

class KnowledgeLoader:
    def __init__(self, db_path: Path = DB_FILE, schema_path: Path = SCHEMA_FILE):
        self.db_path = self._resolve_path(
            db_path,
            "heritage_database.json",
        )
        self.schema_path = self._resolve_path(
            schema_path,
            "rag_metadata_schema.json",
        )
        self.data: Dict[str, Any] = {}
        self.chunks: List[Dict[str, Any]] = []

    @staticmethod
    def _resolve_path(preferred_path: Path, filename: str) -> Path:
        candidates = [
            preferred_path,
            RUNTIME_KNOWLEDGE_DIR / filename,
            BUNDLED_KNOWLEDGE_DIR / filename,
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        return preferred_path

    def load_and_chunk(self) -> List[Dict[str, Any]]:
        """
        Loads the heritage database, validates it, and chunks it into atomic claims.
        Returns a list of chunk dictionaries ready for vector store ingestion.
        """
        if not self.db_path.exists():
            # Issue 21: Clear actionable error message
            raise FileNotFoundError(
                f"Knowledge base not found at {self.db_path}. "
                f"Please ensure '{self.db_path.name}' is deployed to the knowledge directory. "
                f"RAG functionality will not work without this file."
            )

        try:
            with open(self.db_path, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to decode heritage database: {e}")
            raise

        self._process_styles()
        logger.info(f"Loaded {len(self.chunks)} chunks from knowledge base.")
        return self.chunks

    def _process_styles(self):
        """Iterate through styles and process both allowed and disallowed claims."""
        styles = self.data.get("painting_styles", [])
        
        for style in styles:
            style_name = style.get("style_name")
            
            # Process Allowed Claims
            for claim in style.get("claims", []):
                self._create_chunk(style_name, claim, is_allowed=True)
                
            # Process Disallowed Claims
            for dis_claim in style.get("disallowed_claims", []):
                self._create_chunk(style_name, dis_claim, is_allowed=False)

    def _create_chunk(self, style_name: str, claim_data: Dict[str, Any], is_allowed: bool):
        """
        Creates a single vector chunk from a claim object.
        Enforces one-claim-per-chunk strategy.
        """
        
        # Determine ID
        if is_allowed:
            chunk_id = claim_data.get("claim_id")
            if not chunk_id:
                # Generate deterministic ID if missing (shouldn't happen with strict DB, but safe fallback)
                claim_hash = str(uuid.uuid5(uuid.NAMESPACE_DNS, claim_data.get("claim_text", "")))[:8]
                chunk_id = f"{style_name[:3].upper()}_{claim_hash}"
        else:
            # Create ID for disallowed claim
            claim_hash = str(uuid.uuid5(uuid.NAMESPACE_DNS, claim_data.get("claim_text", "")))[:8]
            chunk_id = f"DISALLOW_{style_name[:3].upper()}_{claim_hash}"

        # Flatten Metadata
        canonical_style_name = (style_name or "UNKNOWN").strip().upper().replace(" ", "_")
        metadata = {
            "chunk_id": chunk_id,
            "style_name": canonical_style_name,
            "original_style_name": style_name,
            "claim_type": claim_data.get("claim_type", "unknown") if is_allowed else "disallowed",
            "aggregate_confidence": float(claim_data.get("aggregate_confidence", 0.0)),
            "cross_validated": bool(claim_data.get("cross_validated", False)),
            "allowed_for_generation": is_allowed,
            # Serialize complex objects to string for metadata storage limitations in some vector DBs
            # But usage in code might prefer clean dicts. We'll store flat fields for key filtering
            # and rely on the full document retrieval for details if needed.
            # However, for Chroma, we usually store simple types.
            # Let's verify vector_store implementation. It passes metadata through.
            # We'll stick to simple types for metadata filters.
        }
        
        # Schema-specific notes
        if not is_allowed:
            metadata["disallowed_reason"] = claim_data.get("reason", "Unknown")
        
        # Prepare Text Content
        # We include the style name in the text for context during semantic search
        if is_allowed:
            text_content = f"{style_name}: {claim_data.get('claim_text')}"
        else:
            text_content = f"DISALLOWED CLAIM ({style_name}): {claim_data.get('claim_text')}"

        chunk = {
            "id": chunk_id,
            "text": text_content,
            "metadata": metadata,
            # We preserve the full source data in a separate 'full_data' field if needed, 
            # or just rely on metadata for now.
            # Phase 8 instructions say "Return a structured RAGRetrieval bundle... source_attribution".
            # So we need access to sources.
            # We can serialize sources into JSON string in metadata.
            "sources_json": json.dumps(claim_data.get("sources", [])) if is_allowed else "[]"
        }
        
        # Update metadata with serialized sources for retrieval reconstruction
        metadata["sources_json"] = chunk["sources_json"]
        
        self.chunks.append(chunk)

    def get_chunk_by_id(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """Helper to find a chunk by ID."""
        for c in self.chunks:
            if c["id"] == chunk_id:
                return c
        return None

if __name__ == "__main__":
    # Test run
    logging.basicConfig(level=logging.INFO)
    loader = KnowledgeLoader()
    chunks = loader.load_and_chunk()
    print(f"Loaded {len(chunks)} chunks.")
    if chunks:
        print("Sample Chunk 0:", json.dumps(chunks[0], indent=2))
