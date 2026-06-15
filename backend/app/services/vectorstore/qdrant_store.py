"""Qdrant vector store implementation.

Provides vector storage and similarity search using Qdrant vector database.
"""

import logging
import uuid
from typing import Any

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import PointStruct

from app.core.config import Settings
from app.db.qdrant import check_qdrant_health, get_qdrant_client, initialize_collection
from app.services.vectorstore.base import SearchResult, VectorPayload, VectorStore

logger = logging.getLogger(__name__)


class QdrantVectorStore(VectorStore):
    """Vector storage using Qdrant database.
    
    Features:
    - Automatic collection initialization
    - Batch vector upsert
    - Similarity search with scoring
    - Metadata preservation
    - Health checks
    """

    def __init__(self, client: AsyncQdrantClient, collection_name: str) -> None:
        """Initialize Qdrant vector store.
        
        Args:
            client: Qdrant async client.
            collection_name: Name of the collection to use.
        """
        self.client = client
        self.collection_name = collection_name

    @classmethod
    async def create(cls, settings: Settings) -> "QdrantVectorStore":
        """Factory method to create and initialize a Qdrant vector store.
        
        Args:
            settings: Application settings.
            
        Returns:
            Initialized QdrantVectorStore instance.
        """
        client = await get_qdrant_client(settings)
        await initialize_collection(
            client,
            settings.qdrant_collection_name,
            settings.qdrant_vector_size,
        )
        return cls(client, settings.qdrant_collection_name)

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
        vector_id = str(uuid.uuid4())
        point = PointStruct(
            id=vector_id,
            vector=vector,
            payload=payload.to_dict(),
        )

        await self.client.upsert(
            collection_name=self.collection_name,
            points=[point],
        )

        logger.debug(
            "Vector added",
            extra={
                "vector_id": vector_id,
                "collection": self.collection_name,
            },
        )
        return vector_id

    async def add_vectors(
        self,
        vectors: list[list[float]],
        payloads: list[VectorPayload],
    ) -> list[str]:
        """Add multiple vectors with metadata in batch.
        
        Args:
            vectors: List of embedding vectors.
            payloads: List of metadata payloads.
            
        Returns:
            List of stored vector IDs.
        """
        if len(vectors) != len(payloads):
            raise ValueError("vectors and payloads must have the same length")

        if not vectors:
            return []

        points = []
        vector_ids = []

        for vector, payload in zip(vectors, payloads):
            vector_id = str(uuid.uuid4())
            vector_ids.append(vector_id)
            points.append(
                PointStruct(
                    id=vector_id,
                    vector=vector,
                    payload=payload.to_dict(),
                )
            )

        await self.client.upsert(
            collection_name=self.collection_name,
            points=points,
        )

        logger.info(
            "Batch vectors added",
            extra={
                "count": len(vectors),
                "collection": self.collection_name,
            },
        )
        return vector_ids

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
        try:
            results = await self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold,
            )

            search_results = []
            for result in results:
                search_results.append(
                    SearchResult(
                        chunk_id=result.payload.get("chunk_id", str(result.id)),
                        chunk_text=result.payload.get("chunk_text", ""),
                        score=result.score,
                        payload=result.payload,
                    )
                )

            logger.debug(
                "Search completed",
                extra={
                    "results_count": len(search_results),
                    "collection": self.collection_name,
                },
            )
            return search_results

        except Exception as e:
            logger.error("Search failed", exc_info=True)
            raise

    async def delete_vector(self, vector_id: str) -> bool:
        """Delete a vector by ID.
        
        Args:
            vector_id: ID of the vector to delete.
            
        Returns:
            True if deleted, False if not found.
        """
        try:
            await self.client.delete(
                collection_name=self.collection_name,
                points_selector=[vector_id],
            )
            logger.debug(f"Vector deleted: {vector_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete vector: {vector_id}", exc_info=True)
            return False

    async def clear(self) -> None:
        """Clear all vectors from storage.
        
        This operation removes all points from the collection.
        """
        try:
            # Delete entire collection and recreate it
            await self.client.delete_collection(self.collection_name)
            logger.warning(f"Collection cleared: {self.collection_name}")

            # Recreate empty collection
            from qdrant_client.http.models import Distance, VectorParams

            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=1536, distance=Distance.COSINE),
            )
            logger.info(f"Collection recreated: {self.collection_name}")

        except Exception as e:
            logger.error("Failed to clear collection", exc_info=True)
            raise

    async def health_check(self) -> bool:
        """Check if vector store is healthy.
        
        Returns:
            True if healthy, False otherwise.
        """
        return await check_qdrant_health(self.client)
