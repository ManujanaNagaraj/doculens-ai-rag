"""Dense vector retriever.

This module wraps a vector store search API and normalizes the results for the
hybrid retrieval layer.
"""

import logging
from dataclasses import dataclass

from app.services.vectorstore.base import VectorStore

logger = logging.getLogger(__name__)


@dataclass
class DenseResult:
    """Dense vector search result."""

    rank: int
    chunk_id: str
    chunk_text: str
    score: float
    metadata: dict


class DenseRetriever:
    """Semantic retriever backed by a VectorStore implementation."""

    def __init__(self, vector_store: VectorStore) -> None:
        self.vector_store = vector_store

    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        score_threshold: float | None = None,
    ) -> list[DenseResult]:
        """Search the vector store for semantically similar chunks."""

        search_results = await self.vector_store.search(
            query_vector=query_embedding,
            limit=top_k,
            score_threshold=score_threshold,
        )

        results = [
            DenseResult(
                rank=rank,
                chunk_id=result.chunk_id,
                chunk_text=result.chunk_text,
                score=result.score,
                metadata=result.payload,
            )
            for rank, result in enumerate(search_results)
        ]
        logger.debug("Dense search completed", extra={"results_count": len(results)})
        return results
