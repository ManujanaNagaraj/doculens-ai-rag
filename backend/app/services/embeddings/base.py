"""Embedding service base classes."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class EmbeddingConfig:
    """Configuration for embedding service batching."""

    batch_size: int = 100


class EmbeddingService(ABC):
    """Abstract interface for embedding providers."""

    @abstractmethod
    async def embed_text(self, text: str) -> list[float]:
        """Generate one embedding vector."""

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""

    @abstractmethod
    async def embed_batch(
        self,
        texts: list[str],
        batch_size: int | None = None,
    ) -> list[list[float]]:
        """Generate embeddings with provider-aware batching."""
