"""Qdrant vector database utilities.

This module owns Qdrant client creation, collection initialization, and health
checks used by vector storage and dense retrieval.
"""

import logging

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.http.models import Distance, VectorParams

from app.core.config import Settings

logger = logging.getLogger(__name__)


async def get_qdrant_client(settings: Settings) -> AsyncQdrantClient:
    """Create a Qdrant client and verify connectivity."""

    try:
        client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        await client.get_collections()
        return client
    except Exception as exc:
        logger.error("Failed to connect to Qdrant", exc_info=True)
        raise ConnectionError(f"Cannot connect to Qdrant at {settings.qdrant_url}") from exc


async def initialize_collection(
    client: AsyncQdrantClient,
    collection_name: str,
    vector_size: int = 1536,
    force_recreate: bool = False,
) -> None:
    """Create the configured collection if it does not already exist."""

    try:
        collections = await client.get_collections()
        collection_exists = any(
            collection.name == collection_name for collection in collections.collections
        )

        if collection_exists:
            if not force_recreate:
                return
            await client.delete_collection(collection_name)

        await client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
    except UnexpectedResponse as exc:
        if "already exists" not in str(exc):
            raise


async def check_qdrant_health(client: AsyncQdrantClient) -> bool:
    """Return True when Qdrant responds to collection listing."""

    try:
        await client.get_collections()
        return True
    except Exception:
        logger.error("Qdrant health check failed", exc_info=True)
        return False

