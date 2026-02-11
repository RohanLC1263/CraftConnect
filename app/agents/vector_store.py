"""
ChromaDB Vector Store for Heritage Knowledge Graph

Free, local vector database for RAG retrieval.
No API costs, runs entirely offline.
"""

import logging
import json
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class ChromaVectorStore:
    """
    Vector store using ChromaDB (free, local).
    """

    def __init__(
        self,
        collection_name: str = "heritage_knowledge",
        persist_directory: str = "data/chroma_db",
    ):
        self.collection_name = collection_name
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        self.client = None
        self.collection = None

        self._init_chroma()

    def _init_chroma(self):
        """Initialize ChromaDB client with embeddings"""
        try:
            import chromadb
            from chromadb.config import Settings
            from chromadb.utils import embedding_functions

            embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2"
            )

            # Try new API (v0.4+)
            if hasattr(chromadb, 'PersistentClient'):
                self.client = chromadb.PersistentClient(path=str(self.persist_directory))
            else:
                # Old API (<v0.4)
                self.client = chromadb.Client(
                    Settings(
                        persist_directory=str(self.persist_directory),
                        anonymized_telemetry=False,
                    )
                )

            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                embedding_function=embedding_fn,
                metadata={"description": "Heritage craft knowledge base"},
            )

            logger.info(
                f"ChromaDB ready: {self.collection.count()} documents"
            )

        except ImportError as e:
            logger.warning(
                "ChromaDB or sentence-transformers not installed. "
                "Run: pip install chromadb sentence-transformers"
            )
            logger.debug(e)
            self.client = None
            self.collection = None

        except Exception as e:
            logger.error("Failed to initialize ChromaDB", exc_info=e)
            self.client = None
            self.collection = None

    def add_documents(
        self,
        documents: List[Dict[str, Any]],
        source: str = "heritage_db",
    ):
        if not self.collection:
            logger.warning("ChromaDB unavailable — skipping ingestion")
            return

        if not documents:
            return

        ids, texts, metadatas = [], [], []

        for doc in documents:
            ids.append(doc.get("id"))
            texts.append(doc["text"])

            raw_metadata = {"source": source, **doc.get("metadata", {})}
            cleaned_metadata = {
                k: (v if v is not None else "")
                for k, v in raw_metadata.items()
            }
            metadatas.append(cleaned_metadata)

        self.collection.add(
            ids=ids,
            documents=texts,
            metadatas=metadatas,
        )

        logger.info(f"Ingested {len(documents)} documents into ChromaDB")

    def query(
        self,
        query_text: str,
        k: int = 5,
        min_similarity: float = 0.45,
        metadata_filter: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        if not self.collection:
            return []

        params = {
            "query_texts": [query_text],
            "n_results": k,
        }
        if metadata_filter:
            params["where"] = metadata_filter

        results = self.collection.query(**params)

        retrievals = []

        if results and results.get("ids") and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                distance = results["distances"][0][i]
                similarity = 1.0 / (1.0 + float(distance))

                if similarity < min_similarity:
                    continue

                retrievals.append(
                    {
                        "source_id": doc_id,
                        "text_snippet": results["documents"][0][i],
                        "similarity": similarity,
                        "url": (
                            results["metadatas"][0][i].get("url")
                            if results.get("metadatas")
                            else None
                        ),
                        "metadata": results["metadatas"][0][i],
                    }
                )

        return retrievals


# ------------------------------------------------------------------
# Global accessor
# ------------------------------------------------------------------

_vector_store: Optional[ChromaVectorStore] = None


def get_vector_store() -> Optional[ChromaVectorStore]:
    global _vector_store
    if _vector_store is None:
        _vector_store = ChromaVectorStore()
    return _vector_store
