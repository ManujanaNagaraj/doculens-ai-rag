"""Qdrant vector database client initialization and utilities.

Manages connection to Qdrant, collection creation, and health checks.
"""

import logging

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.http.models import Distance, VectorParams

from app.core.config import Settings

logger = logging.getLogger(__name__)


async def get_qdrant_client(settings: Settings) -> AsyncQdrantClient:
    """Get or create a Qdrant client.
    
    Args:
        settings: Application settings with Qdrant configuration.
        
    Returns:
        AsyncQdrantClient ready for vector operations.
        
    Raises:
        ConnectionError: If unable to connect to Qdrant.
    """
    try:
        client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )

        # Test connection
        await client.get_collections()
        logger.info("Connected to Qdrant", extra={"url": settings.qdrant_url})
        return client

    except Exception as e:
        logger.error("Failed to connect to Qdrant", exc_info=True)
        raise ConnectionError(f"Cannot connect to Qdrant at {settings.qdrant_url}") from e


async def initialize_collection(
    client: AsyncQdrantClient,
    collection_name: str,
    vector_size: int = 1536,
    force_recreate: bool = False,
) -> None:
    """Initialize or verify a Qdrant collection for document chunks.
    
    Args:
        client: Qdrant async client.
        collection_name: Name of the collection.
        vector_size: Dimension of the embedding vectors.
        force_recreate: If True, delete and recreate the collection.
        
    Raises:
        Exception: If collection initialization fails.
    """
    try:
        collections = await client.get_collections()
        collection_exists = any(c.name == collection_name for c in collections.collections)

        if collection_exists:
            if force_recreate:
                logger.warning(f"Deleting existing collection: {collection_name}")
                await client.delete_collection(collection_name)
            else:
                logger.info(f"Collection already exists: {collection_name}")
                return

        # Create collection with embedding vector space
        logger.info(
            "Creating collection",
            extra={
                "collection_name": collection_name,
                "vector_size": vector_size,
            },
        )

        await client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )

        logger.info(f"Collection created successfully: {collection_name}")

    except UnexpectedResponse as e:
        if "already exists" in str(e):
            logger.info(f"Collection already exists: {collection_name}")
        else:
            logger.error("Failed to initialize collection", exc_info=True)
            raise

    except Exception as e:
        logger.error("Unexpected error during collection initialization", exc_info=True)
        raise


async def check_qdrant_health(client: AsyncQdrantClient) -> bool:
    """Check if Qdrant is healthy and accessible.
    
    Args:
        client: Qdrant async client.
        
    Returns:
        True if Qdrant is healthy, False otherwise.
    """
    try:
        await client.get_collections()
        return True
    except Exception as e:
        logger.error("Qdrant health check failed", exc_info=True)
        return False


