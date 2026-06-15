"""Dense retrieval using vector search.

Wrapper around Qdrant for semantic similarity search.
"""

import logging
from dataclasses import dataclass

from app.schemas.document import Chunk
from app.services.vectorstore.base import SearchResult, VectorStore

logger = logging.getLogger(__name__)


@dataclass
class DenseResult:
    """Result from dense vector retrieval."""

    rank: int
    """Result rank position (0-based)."""
    chunk_id: str
    """Chunk identifier."""
    chunk_text: str
    """The chunk text."""
    score: float
    """Similarity score (0-1, higher is more similar)."""
    metadata: dict
    """Full metadata payload."""


class DenseRetriever:
    """Dense semantic retrieval using vector similarity search.
    
    Queries a vector store for semantically similar chunks using
    embedding similarity (typically cosine distance).
    """

    def __init__(self, vector_store: VectorStore) -> None:
        """Initialize dense retriever.
        
        Args:
            vector_store: Vector store instance (e.g., QdrantVectorStore).
        """
        self.vector_store = vector_store
        logger.debug("Initialized DenseRetriever")

    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        score_threshold: float | None = None,
    ) -> list[DenseResult]:
        """Search for semantically similar chunks.
        
        Args:
            query_embedding: Query embedding vector.
            top_k: Maximum number of results to return.
            score_threshold: Minimum similarity score (optional).
            
        Returns:
            List of DenseResult objects ranked by similarity score.
        """
        try:
            search_results = await self.vector_store.search(
                query_vector=query_embedding,
                limit=top_k,
                score_threshold=score_threshold,
            )

            # Convert to DenseResult objects with rankings
            results = []
            for rank, result in enumerate(search_results):
                results.append(
                    DenseResult(
                        rank=rank,
                        chunk_id=result.chunk_id,
                        chunk_text=result.chunk_text,
                        score=result.score,
                        metadata=result.payload,
                    )
                )

            logger.debug(
                "Dense search completed",
                extra={
                    "results_count": len(results),
                    "top_k": top_k,
                    "threshold": score_threshold,
                },
            )

            return results

        except Exception as e:
            logger.error("Dense search failed", exc_info=True)
            raise
