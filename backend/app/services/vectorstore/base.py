"""Vector store base classes.

Defines the persistence/search contract used by dense retrieval.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class VectorPayload:
    """Metadata stored alongside a chunk embedding."""

    chunk_id: str
    chunk_text: str
    source: str
    document_type: str
    page_number: int | None = None
    slide_number: int | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert payload to Qdrant-compatible metadata."""

        return {
            "chunk_id": self.chunk_id,
            "chunk_text": self.chunk_text,
            "source": self.source,
            "document_type": self.document_type,
            "page_number": self.page_number,
            "slide_number": self.slide_number,
        }


@dataclass
class SearchResult:
    """Vector search result."""

    chunk_id: str
    chunk_text: str
    score: float
    payload: dict[str, Any]


class VectorStore(ABC):
    """Abstract vector storage interface."""

    @abstractmethod
    async def add_vector(self, vector: list[float], payload: VectorPayload) -> str:
        """Store one vector."""

    @abstractmethod
    async def add_vectors(
        self,
        vectors: list[list[float]],
        payloads: list[VectorPayload],
    ) -> list[str]:
        """Store multiple vectors."""

    @abstractmethod
    async def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        score_threshold: float | None = None,
    ) -> list[SearchResult]:
        """Search vectors by similarity."""

    @abstractmethod
    async def delete_vector(self, vector_id: str) -> bool:
        """Delete one vector by ID."""

    @abstractmethod
    async def clear(self) -> None:
        """Remove all vectors."""

    @abstractmethod
    async def health_check(self) -> bool:
        """Return vector store health."""
