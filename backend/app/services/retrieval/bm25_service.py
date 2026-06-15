"""BM25 sparse retrieval service.

Implements keyword-based retrieval using the BM25 algorithm.
"""

import logging
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from app.schemas.document import Chunk

logger = logging.getLogger(__name__)


@dataclass
class BM25Result:
    """Result from BM25 retrieval."""

    rank: int
    """Result rank position (0-based)."""
    chunk: Chunk
    """Original chunk."""
    score: float
    """BM25 relevance score."""


class BM25Service:
    """BM25 keyword retrieval service.
    
    Provides sparse retrieval based on keyword matching using the BM25 algorithm.
    Suitable for exact term matching and bag-of-words style queries.
    """

    def __init__(self, chunks: list[Chunk] | None = None) -> None:
        """Initialize BM25 service with chunk corpus.
        
        Args:
            chunks: List of document chunks to index. Can be None for lazy initialization.
        """
        self.chunks = chunks or []
        self.bm25: BM25Okapi | None = None
        
        if chunks:
            self._build_index()

    def _build_index(self) -> None:
        """Build BM25 index from chunk corpus.
        
        Tokenizes chunk text and creates BM25 ranking function.
        """
        if not self.chunks:
            logger.warning("Building BM25 index with empty chunk corpus")
            self.bm25 = BM25Okapi([])
            return

        # Tokenize chunks - simple whitespace split
        corpus = [chunk.text.lower().split() for chunk in self.chunks]
        self.bm25 = BM25Okapi(corpus)
        logger.info(f"BM25 index built with {len(self.chunks)} documents")

    def build_from_chunks(self, chunks: list[Chunk]) -> None:
        """Build index from a new set of chunks.
        
        Args:
            chunks: List of chunks to index.
        """
        self.chunks = chunks
        self._build_index()

    def search(self, query: str, top_k: int = 10) -> list[BM25Result]:
        """Search for chunks using BM25 scoring.
        
        Args:
            query: Search query string.
            top_k: Maximum number of results to return.
            
        Returns:
            List of BM25Result objects ranked by relevance score.
        """
        if not self.bm25 or not self.chunks:
            logger.warning("BM25 index not initialized or empty corpus")
            return []

        # Tokenize query
        query_tokens = query.lower().split()
        
        if not query_tokens:
            logger.warning("Empty query provided to BM25 search")
            return []

        # Calculate BM25 scores for all documents
        scores = self.bm25.get_scores(query_tokens)

        # Create results with scores
        results_with_scores = [
            (idx, score) for idx, score in enumerate(scores) if score > 0
        ]

        # Sort by score descending
        results_with_scores.sort(key=lambda x: x[1], reverse=True)

        # Take top_k
        top_results = results_with_scores[:top_k]

        # Create BM25Result objects with rankings
        results = []
        for rank, (idx, score) in enumerate(top_results):
            results.append(
                BM25Result(
                    rank=rank,
                    chunk=self.chunks[idx],
                    score=score,
                )
            )

        logger.debug(
            "BM25 search completed",
            extra={
                "query": query,
                "results_count": len(results),
                "top_k": top_k,
            },
        )

        return results
