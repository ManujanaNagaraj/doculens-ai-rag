"""Embedding service base classes.

Define the embedding service interface and configuration.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class EmbeddingConfig:
    """Configuration for embedding service."""

    batch_size: int = 100
    """Maximum number of texts to embed in a single request."""


class EmbeddingService(ABC):
    """Abstract base class for embedding services."""

    @abstractmethod
    async def embed_text(self, text: str) -> list[float]:
        """Generate embedding for a single text.
        
        Args:
            text: Text to embed.
            
        Returns:
            Embedding vector as list of floats.
        """

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed.
            
        Returns:
            List of embedding vectors.
        """

    @abstractmethod
    async def embed_batch(self, texts: list[str], batch_size: int | None = None) -> list[list[float]]:
        """Generate embeddings with automatic batching.
        
        Args:
            texts: List of texts to embed.
            batch_size: Optional override for batch size.
            
        Returns:
            List of embedding vectors in same order as input texts.
        """
