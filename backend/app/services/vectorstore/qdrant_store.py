"""Qdrant vector store implementation."""

import logging
import uuid

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import PointStruct

from app.core.config import Settings
from app.db.qdrant import check_qdrant_health, get_qdrant_client, initialize_collection
from app.services.vectorstore.base import SearchResult, VectorPayload, VectorStore

logger = logging.getLogger(__name__)


class QdrantVectorStore(VectorStore):
    """Vector storage and similarity search backed by Qdrant."""

    def __init__(self, client: AsyncQdrantClient, collection_name: str) -> None:
        self.client = client
        self.collection_name = collection_name

    @classmethod
    def from_settings(cls, settings: Settings) -> "QdrantVectorStore":
        """Create a Qdrant store without performing network I/O."""

        client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        return cls(client, settings.qdrant_collection_name)

    @classmethod
    async def create(cls, settings: Settings) -> "QdrantVectorStore":
        """Create and initialize a Qdrant-backed vector store."""

        client = await get_qdrant_client(settings)
        await initialize_collection(
            client,
            settings.qdrant_collection_name,
            settings.qdrant_vector_size,
        )
        return cls(client, settings.qdrant_collection_name)

    async def add_vector(self, vector: list[float], payload: VectorPayload) -> str:
        """Store one vector with metadata."""

        vector_id = str(uuid.uuid4())
        await self.client.upsert(
            collection_name=self.collection_name,
            points=[
                PointStruct(
                    id=vector_id,
                    vector=vector,
                    payload=payload.to_dict(),
                )
            ],
        )
        return vector_id

    async def add_vectors(
        self,
        vectors: list[list[float]],
        payloads: list[VectorPayload],
    ) -> list[str]:
        """Store multiple vectors in one upsert."""

        if len(vectors) != len(payloads):
            raise ValueError("vectors and payloads must have the same length")

        vector_ids = [str(uuid.uuid4()) for _ in vectors]
        points = [
            PointStruct(id=vector_id, vector=vector, payload=payload.to_dict())
            for vector_id, vector, payload in zip(vector_ids, vectors, payloads)
        ]

        if points:
            await self.client.upsert(collection_name=self.collection_name, points=points)

        return vector_ids

    async def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        score_threshold: float | None = None,
    ) -> list[SearchResult]:
        """Search vectors by similarity."""

        results = await self.client.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            limit=limit,
            score_threshold=score_threshold,
        )

        return [
            SearchResult(
                chunk_id=result.payload.get("chunk_id", str(result.id)),
                chunk_text=result.payload.get("chunk_text", ""),
                score=result.score,
                payload=result.payload or {},
            )
            for result in results
        ]

    async def delete_vector(self, vector_id: str) -> bool:
        """Delete one vector by ID."""

        await self.client.delete(
            collection_name=self.collection_name,
            points_selector=[vector_id],
        )
        return True

    async def clear(self) -> None:
        """Remove all vectors from the collection."""

        await self.client.delete_collection(self.collection_name)

    async def health_check(self) -> bool:
        """Check Qdrant health."""

        return await check_qdrant_health(self.client)
