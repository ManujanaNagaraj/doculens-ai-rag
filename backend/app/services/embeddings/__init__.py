"""Embedding services.

Provides text embedding generation with support for multiple backends.
"""

from app.services.embeddings.base import EmbeddingConfig, EmbeddingService
from app.services.embeddings.openai_embeddings import OpenAIEmbeddingService

__all__ = [
    "EmbeddingService",
    "EmbeddingConfig",
    "OpenAIEmbeddingService",
]
