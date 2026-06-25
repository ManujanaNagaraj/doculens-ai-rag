"""Hybrid retriever.

HybridRetriever is the retrieval-first boundary for the RAG pipeline. It runs
BM25 and dense vector retrieval, fuses both result sets with RRF, and returns
the top ranked context candidates.
"""

import logging
from dataclasses import dataclass

from app.services.retrieval.bm25_service import BM25Service
from app.services.retrieval.dense_retriever import DenseRetriever
from app.services.retrieval.rrf import RRFResult, ReciprocalRankFusion

logger = logging.getLogger(__name__)


@dataclass
class HybridRetrievalConfig:
    """Configuration for hybrid retrieval behavior."""

    rrf_k: int = 60
    top_k: int = 10
    min_bm25_score: float = 0.0
    min_dense_score: float = 0.0


class HybridRetriever:
    """Combine sparse and dense retrieval, then rank with RRF."""

    def __init__(
        self,
        bm25_service: BM25Service,
        dense_retriever: DenseRetriever,
        config: HybridRetrievalConfig | None = None,
    ) -> None:
        self.bm25_service = bm25_service
        self.dense_retriever = dense_retriever
        self.config = config or HybridRetrievalConfig()
        self.rrf = ReciprocalRankFusion(k=self.config.rrf_k)

    async def retrieve(
        self,
        query: str,
        query_embedding: list[float],
        top_k: int | None = None,
    ) -> list[RRFResult]:
        """Retrieve top context chunks with BM25, vector search, and RRF."""

        result_limit = top_k or self.config.top_k
        logger.info(
            "Starting hybrid retrieval",
            extra={"query": query, "top_k": result_limit},
        )

        bm25_results = [
            result
            for result in self.bm25_service.search(query, top_k=result_limit)
            if result.score >= self.config.min_bm25_score
        ]
        dense_results = await self.dense_retriever.search(
            query_embedding=query_embedding,
            top_k=result_limit,
            score_threshold=self.config.min_dense_score,
        )

        result_sets = {
            "bm25": [
                (self._bm25_item_id(result.chunk), result.chunk)
                for result in bm25_results
            ],
            "dense": [(result.chunk_id, result) for result in dense_results],
        }

        fused_results = self.rrf.fuse(result_sets)[:result_limit]
        logger.info(
            "Hybrid retrieval completed",
            extra={"retrieval_count": len(fused_results), "top_k": result_limit},
        )
        return fused_results

    @staticmethod
    def _bm25_item_id(chunk) -> str:
        """Create a stable enough in-memory ID for a BM25 chunk."""

        metadata = chunk.metadata
        return (
            f"{metadata.file_name}:"
            f"{metadata.page_number or metadata.slide_number or 0}:"
            f"{chunk.text[:80]}"
        )
