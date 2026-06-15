"""Vector store base classes.

Define the vector store interface for semantic search and storage.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class VectorPayload:
    """Metadata payload for vectors in storage."""

    chunk_id: str
    """Unique identifier for the chunk."""
    chunk_text: str
    """Original chunk text."""
    source: str
    """Source file name."""
    document_type: str
    """Document type (pdf, docx, pptx, txt)."""
    page_number: int | None = None
    """Page number for PDF documents."""
    slide_number: int | None = None
    """Slide number for PPTX presentations."""

    def to_dict(self) -> dict[str, Any]:
        """Convert payload to dictionary for storage."""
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
    """Result from a similarity search."""

    chunk_id: str
    """Chunk identifier."""
    chunk_text: str
    """The actual chunk text."""
    score: float
    """Similarity score."""
    payload: dict[str, Any]
    """Full metadata payload."""


class VectorStore(ABC):
    """Abstract base class for vector storage implementations."""

    @abstractmethod
    async def add_vector(
        self,
        vector: list[float],
        payload: VectorPayload,
    ) -> str:
        """Add a single vector with metadata.
        
        Args:
            vector: Embedding vector.
            payload: Metadata for the vector.
            
        Returns:
            ID of the stored vector.
        """

    @abstractmethod
    async def add_vectors(
        self,
        vectors: list[list[float]],
        payloads: list[VectorPayload],
    ) -> list[str]:
        """Add multiple vectors with metadata.
        
        Args:
            vectors: List of embedding vectors.
            payloads: List of metadata payloads.
            
        Returns:
            List of stored vector IDs.
        """

    @abstractmethod
    async def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        score_threshold: float | None = None,
    ) -> list[SearchResult]:
        """Search for similar vectors.
        
        Args:
            query_vector: Query embedding vector.
            limit: Maximum number of results.
            score_threshold: Minimum similarity score.
            
        Returns:
            List of search results sorted by relevance.
        """

    @abstractmethod
    async def delete_vector(self, vector_id: str) -> bool:
        """Delete a vector by ID.
        
        Args:
            vector_id: ID of the vector to delete.
            
        Returns:
            True if deleted, False if not found.
        """

    @abstractmethod
    async def clear(self) -> None:
        """Clear all vectors from storage."""

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if vector store is healthy and accessible.
        
        Returns:
            True if healthy, False otherwise.
        """
