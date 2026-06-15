"""OpenAI text embeddings implementation.

Provides async embedding generation using OpenAI's text-embedding-3-small model
with batch support and retry handling.
"""

import asyncio
import logging
from typing import Any

import httpx
from openai import AsyncOpenAI, RateLimitError

from app.core.config import Settings
from app.services.embeddings.base import EmbeddingConfig, EmbeddingService

logger = logging.getLogger(__name__)


class OpenAIEmbeddingService(EmbeddingService):
    """Generate embeddings using OpenAI's text-embedding-3-small model.
    
    Features:
    - Async implementation with proper concurrency handling
    - Automatic batching for large text sets
    - Retry handling with exponential backoff
    - Structured logging for monitoring
    """

    def __init__(self, settings: Settings, config: EmbeddingConfig | None = None) -> None:
        """Initialize OpenAI embedding service.
        
        Args:
            settings: Application settings containing API key and model config.
            config: Optional embedding configuration.
        """
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY must be configured")

        self.settings = settings
        self.config = config or EmbeddingConfig(batch_size=settings.openai_embedding_batch_size)
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    async def embed_text(self, text: str) -> list[float]:
        """Generate embedding for a single text.
        
        Args:
            text: Text to embed.
            
        Returns:
            Embedding vector as list of floats.
        """
        embeddings = await self.embed_texts([text])
        return embeddings[0]

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts with retry handling.
        
        Args:
            texts: List of texts to embed.
            
        Returns:
            List of embedding vectors in same order as input texts.
        """
        if not texts:
            return []

        max_retries = 3
        base_delay = 1.0

        for attempt in range(max_retries):
            try:
                logger.info(
                    "Requesting embeddings",
                    extra={
                        "text_count": len(texts),
                        "model": self.model,
                        "attempt": attempt + 1,
                    },
                )

                response = await self.client.embeddings.create(
                    input=texts,
                    model=self.model,
                )

                # Sort by index to ensure order matches input
                embeddings = sorted(response.data, key=lambda x: x.index)
                return [item.embedding for item in embeddings]

            except RateLimitError as e:
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    logger.warning(
                        "Rate limit hit, retrying",
                        extra={"delay": delay, "attempt": attempt + 1},
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error("Max retries exceeded for embeddings", exc_info=True)
                    raise

            except httpx.HTTPError as e:
                logger.error("HTTP error during embedding", exc_info=True)
                raise

            except Exception as e:
                logger.error("Unexpected error during embedding", exc_info=True)
                raise

    async def embed_batch(self, texts: list[str], batch_size: int | None = None) -> list[list[float]]:
        """Generate embeddings with automatic batching.
        
        Splits large text sets into batches to respect OpenAI rate limits
        and improve reliability.
        
        Args:
            texts: List of texts to embed.
            batch_size: Optional override for batch size.
            
        Returns:
            List of embedding vectors in same order as input texts.
        """
        if not texts:
            return []

        batch_size = batch_size or self.config.batch_size
        all_embeddings: list[list[float] | None] = [None] * len(texts)

        # Process texts in batches
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            batch_embeddings = await self.embed_texts(batch)

            for j, embedding in enumerate(batch_embeddings):
                all_embeddings[i + j] = embedding

        return [emb for emb in all_embeddings if emb is not None]

    async def close(self) -> None:
        """Close the OpenAI client connection."""
        await self.client.close()
