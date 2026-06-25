"""OpenAI embedding service.

Generates query and document embeddings with text-embedding-3-small. This
service is separate from GPT response generation so retrieval can be tested and
overridden independently.
"""

import asyncio
import logging

from openai import APIConnectionError, APIStatusError, AsyncOpenAI, RateLimitError

from app.core.config import Settings
from app.services.embeddings.base import EmbeddingConfig, EmbeddingService

logger = logging.getLogger(__name__)


class OpenAIEmbeddingService(EmbeddingService):
    """Async embedding provider backed by OpenAI."""

    def __init__(self, settings: Settings, config: EmbeddingConfig | None = None) -> None:
        self.settings = settings
        self.config = config or EmbeddingConfig(
            batch_size=settings.openai_embedding_batch_size
        )
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key or "missing-openai-api-key"
        )
        self.model = settings.openai_embedding_model

    async def embed_text(self, text: str) -> list[float]:
        """Generate an embedding for a single text string."""

        embeddings = await self.embed_texts([text])
        return embeddings[0]

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings with retry handling for rate limits."""

        if not texts:
            return []
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY must be configured")

        for attempt in range(3):
            try:
                response = await self.client.embeddings.create(
                    input=texts,
                    model=self.model,
                )
                embeddings = sorted(response.data, key=lambda item: item.index)
                return [item.embedding for item in embeddings]
            except RateLimitError:
                if attempt == 2:
                    logger.error("Embedding rate limit exceeded", exc_info=True)
                    raise
                await asyncio.sleep(2**attempt)
            except (APIConnectionError, APIStatusError):
                logger.error("Embedding request failed", exc_info=True)
                raise

        return []

    async def embed_batch(
        self,
        texts: list[str],
        batch_size: int | None = None,
    ) -> list[list[float]]:
        """Generate embeddings in batches while preserving input order."""

        if not texts:
            return []

        size = batch_size or self.config.batch_size
        embeddings: list[list[float]] = []

        for start in range(0, len(texts), size):
            embeddings.extend(await self.embed_texts(texts[start : start + size]))

        return embeddings
