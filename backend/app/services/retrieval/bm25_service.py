"""BM25 sparse retrieval service.

This module implements keyword retrieval over already-indexed document chunks.
It performs no parsing, embedding, or generation work.
"""

import logging
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from app.schemas.document import Chunk

logger = logging.getLogger(__name__)


@dataclass
class BM25Result:
    """Single BM25 result with rank, source chunk, and sparse score."""

    rank: int
    chunk: Chunk
    score: float


class BM25Service:
    """Keyword retriever backed by an in-memory BM25 index."""

    def __init__(self, chunks: list[Chunk] | None = None) -> None:
        self.chunks = chunks or []
        self.bm25: BM25Okapi | None = None
        self._build_index()

    def _build_index(self) -> None:
        """Build or clear the BM25 index from the current chunk corpus."""

        if not self.chunks:
            logger.warning("Building BM25 index with empty chunk corpus")
            self.bm25 = None
            return

        corpus = [chunk.text.lower().split() for chunk in self.chunks]
        self.bm25 = BM25Okapi(corpus)
        logger.info("BM25 index built", extra={"chunk_count": len(self.chunks)})

    def build_from_chunks(self, chunks: list[Chunk]) -> None:
        """Replace the indexed corpus."""

        self.chunks = chunks
        self._build_index()

    def search(self, query: str, top_k: int = 10) -> list[BM25Result]:
        """Return top keyword matches for a query."""

        if not self.bm25 or not self.chunks:
            logger.warning("BM25 index not initialized or empty corpus")
            return []

        query_tokens = query.lower().split()
        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)
        scored_indices = [
            (index, score) for index, score in enumerate(scores) if score > 0
        ]
        scored_indices.sort(key=lambda item: item[1], reverse=True)

        return [
            BM25Result(rank=rank, chunk=self.chunks[index], score=float(score))
            for rank, (index, score) in enumerate(scored_indices[:top_k])
        ]
