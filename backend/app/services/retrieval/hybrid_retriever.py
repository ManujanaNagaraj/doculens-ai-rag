"""Hybrid retrieval combining BM25 and vector search.

Orchestrates sparse and dense retrieval methods, then fuses results
using Reciprocal Rank Fusion for improved ranking.
"""

import logging
from dataclasses import dataclass

from app.services.retrieval.bm25_service import BM25Service
from app.services.retrieval.dense_retriever import DenseRetriever
from app.services.retrieval.rrf import ReciprocalRankFusion, RRFResult

logger = logging.getLogger(__name__)


@dataclass
class HybridRetrievalConfig:
    """Configuration for hybrid retrieval."""

    bm25_weight: float = 1.0
    """Weight for BM25 in RRF (not used directly, for future weighting)."""
    dense_weight: float = 1.0
    """Weight for dense retrieval in RRF (not used directly, for future weighting)."""
    rrf_k: int = 60
    """Constant k for RRF formula."""
    top_k: int = 10
    """Number of top results to return."""
    min_bm25_score: float = 0.0
    """Minimum BM25 score for inclusion."""
    min_dense_score: float = 0.0
    """Minimum dense similarity score for inclusion."""


class HybridRetriever:
    """Hybrid retriever combining sparse and dense search.
    
    Flow:
        1. Query tokenized
        2. BM25 search on chunks
        3. Vector search on embeddings
        4. RRF fusion of both result sets
        5. Final ranked results
    
    Advantages:
    - Combines keyword matching (BM25) with semantic similarity (dense)
    - Handles both exact phrase and conceptual queries
    - RRF provides robust combination of heterogeneous ranking signals
    """

    def __init__(
        self,
        bm25_service: BM25Service,
        dense_retriever: DenseRetriever,
        config: HybridRetrievalConfig | None = None,
    ) -> None:
        """Initialize hybrid retriever.
        
        Args:
            bm25_service: BM25 service for sparse retrieval.
            dense_retriever: Dense retriever for semantic search.
            config: Optional configuration for hybrid retrieval.
        """
        self.bm25_service = bm25_service
        self.dense_retriever = dense_retriever
        self.config = config or HybridRetrievalConfig()
        self.rrf = ReciprocalRankFusion(k=self.config.rrf_k)
        logger.debug(f"Initialized HybridRetriever with config: {self.config}")

    async def retrieve(
        self,
        query: str,
        query_embedding: list[float],
        top_k: int | None = None,
    ) -> list[RRFResult]:
        """Retrieve chunks using hybrid search.
        
        Performs both BM25 and dense retrieval, then fuses results using RRF.
        
        Args:
            query: Text query for BM25 search.
            query_embedding: Embedding vector for dense search.
            top_k: Number of top results (uses config.top_k if not provided).
            
        Returns:
            List of RRFResult objects with fused rankings.
        """
        top_k = top_k or self.config.top_k

        logger.info(
            "Starting hybrid retrieval",
            extra={
                "query_length": len(query),
                "embedding_dim": len(query_embedding),
                "top_k": top_k,
            },
        )

        # Perform BM25 search
        bm25_results = self.bm25_service.search(query, top_k=top_k)

        # Filter by minimum score
        bm25_results = [
            r for r in bm25_results if r.score >= self.config.min_bm25_score
        ]

        logger.debug(f"BM25 returned {len(bm25_results)} results")

        # Perform dense retrieval
        dense_results = await self.dense_retriever.search(
            query_embedding=query_embedding,
            top_k=top_k,
            score_threshold=self.config.min_dense_score,
        )

        logger.debug(f"Dense retrieval returned {len(dense_results)} results")

        # Prepare result sets for RRF
        result_sets = {
            "bm25": [
                (r.chunk.metadata.file_name + f":{r.chunk.text[:50]}", r.chunk)
                for r in bm25_results
            ],
            "dense": [
                (r.chunk_id, r)
                for r in dense_results
            ],
        }

        # Apply RRF fusion
        fused_results = self.rrf.fuse(result_sets)

        # Limit to top_k
        final_results = fused_results[:top_k]

        logger.info(
            "Hybrid retrieval completed",
            extra={
                "final_results": len(final_results),
                "top_k": top_k,
                "top_score": final_results[0].rrf_score if final_results else 0,
            },
        )

        return final_results
