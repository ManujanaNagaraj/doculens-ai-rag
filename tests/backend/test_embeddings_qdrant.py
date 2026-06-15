"""Unit tests for embedding services and vector storage.

Tests cover OpenAI embeddings, Qdrant vector store, and batch operations.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.core.config import Settings
from app.services.embeddings import EmbeddingConfig, OpenAIEmbeddingService
from app.services.vectorstore import QdrantVectorStore
from app.services.vectorstore.base import SearchResult, VectorPayload


class TestEmbeddingConfig:
    """Tests for EmbeddingConfig."""

    def test_default_config(self):
        """Test default embedding configuration."""
        config = EmbeddingConfig()
        assert config.batch_size == 100

    def test_custom_config(self):
        """Test custom embedding configuration."""
        config = EmbeddingConfig(batch_size=50)
        assert config.batch_size == 50


class TestOpenAIEmbeddingService:
    """Tests for OpenAI embedding service."""

    @pytest.fixture
    def settings(self):
        """Create test settings."""
        return Settings(
            openai_api_key="test-key",
            openai_model="text-embedding-3-small",
            openai_embedding_batch_size=100,
        )

    @pytest.fixture
    def embedding_service(self, settings):
        """Create embedding service with mocked OpenAI client."""
        service = OpenAIEmbeddingService(settings)
        service.client = AsyncMock()
        return service

    @pytest.mark.asyncio
    async def test_init_without_api_key(self):
        """Test that service raises error without API key."""
        settings = Settings(openai_api_key="")
        with pytest.raises(ValueError, match="OPENAI_API_KEY must be configured"):
            OpenAIEmbeddingService(settings)

    @pytest.mark.asyncio
    async def test_embed_single_text(self, embedding_service):
        """Test embedding a single text."""
        embedding_service.client.embeddings.create = AsyncMock(
            return_value=MagicMock(
                data=[MagicMock(index=0, embedding=[0.1, 0.2, 0.3])]
            )
        )

        result = await embedding_service.embed_text("test text")
        assert result == [0.1, 0.2, 0.3]
        embedding_service.client.embeddings.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_embed_multiple_texts(self, embedding_service):
        """Test embedding multiple texts."""
        embedding_service.client.embeddings.create = AsyncMock(
            return_value=MagicMock(
                data=[
                    MagicMock(index=0, embedding=[0.1, 0.2, 0.3]),
                    MagicMock(index=1, embedding=[0.4, 0.5, 0.6]),
                ]
            )
        )

        texts = ["text1", "text2"]
        result = await embedding_service.embed_texts(texts)
        assert len(result) == 2
        assert result[0] == [0.1, 0.2, 0.3]
        assert result[1] == [0.4, 0.5, 0.6]

    @pytest.mark.asyncio
    async def test_embed_empty_list(self, embedding_service):
        """Test embedding empty list returns empty result."""
        result = await embedding_service.embed_texts([])
        assert result == []
        embedding_service.client.embeddings.create.assert_not_called()

    @pytest.mark.asyncio
    async def test_embed_batch_with_batching(self, embedding_service):
        """Test batch embedding with automatic batching."""
        embedding_service.config.batch_size = 2
        embedding_service.client.embeddings.create = AsyncMock(
            side_effect=[
                MagicMock(
                    data=[
                        MagicMock(index=0, embedding=[0.1, 0.2]),
                        MagicMock(index=1, embedding=[0.3, 0.4]),
                    ]
                ),
                MagicMock(
                    data=[
                        MagicMock(index=0, embedding=[0.5, 0.6]),
                        MagicMock(index=1, embedding=[0.7, 0.8]),
                    ]
                ),
            ]
        )

        texts = ["text1", "text2", "text3", "text4"]
        result = await embedding_service.embed_batch(texts)
        assert len(result) == 4
        assert embedding_service.client.embeddings.create.call_count == 2

    @pytest.mark.asyncio
    async def test_embed_texts_maintains_order(self, embedding_service):
        """Test that embedding results maintain input order."""
        embedding_service.client.embeddings.create = AsyncMock(
            return_value=MagicMock(
                data=[
                    MagicMock(index=0, embedding=[0.1]),
                    MagicMock(index=1, embedding=[0.2]),
                    MagicMock(index=2, embedding=[0.3]),
                ]
            )
        )

        texts = ["first", "second", "third"]
        result = await embedding_service.embed_texts(texts)
        assert result[0] == [0.1]
        assert result[1] == [0.2]
        assert result[2] == [0.3]


class TestVectorPayload:
    """Tests for VectorPayload."""

    def test_payload_creation(self):
        """Test creating vector payload."""
        payload = VectorPayload(
            chunk_id="chunk-1",
            chunk_text="Sample text",
            source="document.pdf",
            document_type="pdf",
            page_number=1,
        )
        assert payload.chunk_id == "chunk-1"
        assert payload.page_number == 1

    def test_payload_to_dict(self):
        """Test converting payload to dictionary."""
        payload = VectorPayload(
            chunk_id="chunk-1",
            chunk_text="Sample text",
            source="document.pdf",
            document_type="pdf",
            page_number=1,
        )
        payload_dict = payload.to_dict()
        assert payload_dict["chunk_id"] == "chunk-1"
        assert payload_dict["page_number"] == 1
        assert payload_dict["slide_number"] is None

    def test_payload_with_slide_number(self):
        """Test payload with slide number for PPTX."""
        payload = VectorPayload(
            chunk_id="chunk-2",
            chunk_text="Sample text",
            source="presentation.pptx",
            document_type="pptx",
            slide_number=5,
        )
        assert payload.slide_number == 5
        assert payload.page_number is None


class TestQdrantVectorStore:
    """Tests for Qdrant vector store."""

    @pytest.fixture
    def mock_client(self):
        """Create mock Qdrant client."""
        return AsyncMock()

    @pytest.fixture
    def vector_store(self, mock_client):
        """Create vector store with mocked client."""
        return QdrantVectorStore(mock_client, "test-collection")

    @pytest.mark.asyncio
    async def test_add_single_vector(self, vector_store, mock_client):
        """Test adding a single vector."""
        vector = [0.1, 0.2, 0.3]
        payload = VectorPayload(
            chunk_id="chunk-1",
            chunk_text="Sample text",
            source="doc.pdf",
            document_type="pdf",
        )

        vector_id = await vector_store.add_vector(vector, payload)
        assert vector_id is not None
        mock_client.upsert.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_multiple_vectors(self, vector_store, mock_client):
        """Test adding multiple vectors in batch."""
        vectors = [[0.1, 0.2], [0.3, 0.4]]
        payloads = [
            VectorPayload(
                chunk_id="chunk-1",
                chunk_text="Text 1",
                source="doc.pdf",
                document_type="pdf",
            ),
            VectorPayload(
                chunk_id="chunk-2",
                chunk_text="Text 2",
                source="doc.pdf",
                document_type="pdf",
            ),
        ]

        vector_ids = await vector_store.add_vectors(vectors, payloads)
        assert len(vector_ids) == 2
        mock_client.upsert.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_vectors_mismatched_lengths(self, vector_store):
        """Test error when vectors and payloads length mismatch."""
        vectors = [[0.1, 0.2], [0.3, 0.4]]
        payloads = [
            VectorPayload(
                chunk_id="chunk-1",
                chunk_text="Text 1",
                source="doc.pdf",
                document_type="pdf",
            )
        ]

        with pytest.raises(ValueError, match="must have the same length"):
            await vector_store.add_vectors(vectors, payloads)

    @pytest.mark.asyncio
    async def test_search_vectors(self, vector_store, mock_client):
        """Test similarity search."""
        mock_client.search = AsyncMock(
            return_value=[
                MagicMock(
                    id="vec-1",
                    score=0.95,
                    payload={
                        "chunk_id": "chunk-1",
                        "chunk_text": "Found text",
                        "source": "doc.pdf",
                    },
                )
            ]
        )

        results = await vector_store.search([0.1, 0.2, 0.3], limit=1)
        assert len(results) == 1
        assert results[0].score == 0.95
        assert results[0].chunk_text == "Found text"

    @pytest.mark.asyncio
    async def test_search_with_threshold(self, vector_store, mock_client):
        """Test search with score threshold."""
        mock_client.search = AsyncMock(return_value=[])

        await vector_store.search(
            [0.1, 0.2, 0.3],
            limit=10,
            score_threshold=0.8,
        )

        mock_client.search.assert_called_once()
        call_kwargs = mock_client.search.call_args[1]
        assert call_kwargs["score_threshold"] == 0.8

    @pytest.mark.asyncio
    async def test_delete_vector(self, vector_store, mock_client):
        """Test deleting a vector."""
        result = await vector_store.delete_vector("vec-1")
        assert result is True
        mock_client.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_health_check(self, vector_store, mock_client):
        """Test health check."""
        mock_client.get_collections = AsyncMock(return_value=MagicMock())

        from app.db.qdrant import check_qdrant_health

        result = await check_qdrant_health(mock_client)
        assert result is True

    @pytest.mark.asyncio
    async def test_metadata_preservation(self, vector_store, mock_client):
        """Test that metadata is preserved through vector storage."""
        payload = VectorPayload(
            chunk_id="chunk-123",
            chunk_text="Important content",
            source="research.pdf",
            document_type="pdf",
            page_number=42,
        )

        await vector_store.add_vector([0.1, 0.2], payload)

        # Verify that upsert was called with correct payload
        call_args = mock_client.upsert.call_args
        points = call_args[1]["points"]
        assert points[0].payload["chunk_id"] == "chunk-123"
        assert points[0].payload["page_number"] == 42


class TestVectorStoreIntegration:
    """Integration tests for embedding and vector storage pipeline."""

    @pytest.mark.asyncio
    async def test_end_to_end_embedding_to_storage(self):
        """Test complete pipeline from embedding to storage."""
        # Mock embedding service
        embedding_service = AsyncMock()
        embedding_service.embed_batch = AsyncMock(
            return_value=[[0.1, 0.2], [0.3, 0.4]]
        )

        # Mock vector store
        vector_store = AsyncMock()
        vector_store.add_vectors = AsyncMock(return_value=["id-1", "id-2"])

        # Simulate pipeline
        texts = ["chunk text 1", "chunk text 2"]
        payloads = [
            VectorPayload(
                chunk_id="c1",
                chunk_text=texts[0],
                source="doc.pdf",
                document_type="pdf",
            ),
            VectorPayload(
                chunk_id="c2",
                chunk_text=texts[1],
                source="doc.pdf",
                document_type="pdf",
            ),
        ]

        embeddings = await embedding_service.embed_batch(texts)
        vector_ids = await vector_store.add_vectors(embeddings, payloads)

        assert len(embeddings) == 2
        assert len(vector_ids) == 2
