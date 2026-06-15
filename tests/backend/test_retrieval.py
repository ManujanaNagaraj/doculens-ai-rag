"""Unit tests for hybrid retrieval system.

Tests cover BM25, dense retrieval, RRF fusion, and integrated hybrid search.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.schemas.document import Chunk, DocumentMetadata
from app.services.retrieval import (
    BM25Result,
    BM25Service,
    DenseResult,
    DenseRetriever,
    HybridRetriever,
    HybridRetrievalConfig,
    ReciprocalRankFusion,
    RRFResult,
)


class TestBM25Service:
    """Tests for BM25 retrieval service."""

    @pytest.fixture
    def sample_chunks(self):
        """Create sample document chunks."""
        metadata = DocumentMetadata(
            file_name="test.pdf",
            document_type="pdf",
            page_number=1,
        )
        return [
            Chunk(
                text="The quick brown fox jumps over the lazy dog",
                metadata=metadata,
            ),
            Chunk(
                text="Python is a popular programming language",
                metadata=metadata,
            ),
            Chunk(
                text="Machine learning models require large datasets",
                metadata=metadata,
            ),
            Chunk(
                text="The fox and the dog are common animals",
                metadata=metadata,
            ),
        ]

    @pytest.fixture
    def bm25_service(self, sample_chunks):
        """Create BM25 service with sample chunks."""
        return BM25Service(chunks=sample_chunks)

    def test_initialization(self, sample_chunks):
        """Test BM25 service initialization."""
        service = BM25Service(chunks=sample_chunks)
        assert service.chunks == sample_chunks
        assert service.bm25 is not None

    def test_lazy_initialization(self):
        """Test BM25 service without initial chunks."""
        service = BM25Service()
        assert service.chunks == []
        assert service.bm25 is None

    def test_build_from_chunks(self, sample_chunks):
        """Test building index from chunks."""
        service = BM25Service()
        service.build_from_chunks(sample_chunks)
        assert len(service.chunks) == 4

    def test_search_returns_results(self, bm25_service):
        """Test BM25 search returns ranked results."""
        results = bm25_service.search("python", top_k=2)
        assert len(results) > 0
        assert all(isinstance(r, BM25Result) for r in results)
        assert results[0].rank == 0

    def test_search_score_ordering(self, bm25_service):
        """Test results are ordered by score."""
        results = bm25_service.search("python language", top_k=10)
        if results:  # Only check if we get results
            assert all(results[i].score >= results[i + 1].score for i in range(len(results) - 1))

    def test_search_top_k_limit(self, bm25_service):
        """Test top_k limit is respected."""
        results = bm25_service.search("the", top_k=2)
        assert len(results) <= 2

    def test_search_empty_query(self, bm25_service):
        """Test search with empty query."""
        results = bm25_service.search("", top_k=10)
        assert results == []

    def test_search_nonexistent_term(self, bm25_service):
        """Test search for nonexistent term."""
        results = bm25_service.search("nonexistentword123", top_k=10)
        assert results == []

    def test_search_preserves_metadata(self, bm25_service, sample_chunks):
        """Test that chunk metadata is preserved."""
        results = bm25_service.search("python", top_k=10)
        assert all(hasattr(r.chunk, "metadata") for r in results)


class TestReciprocalRankFusion:
    """Tests for RRF implementation."""

    @pytest.fixture
    def rrf(self):
        """Create RRF instance."""
        return ReciprocalRankFusion(k=60)

    def test_single_retrieval_method(self, rrf):
        """Test RRF with single retrieval method."""
        result_sets = {
            "method1": [
                ("doc1", {"text": "doc1"}),
                ("doc2", {"text": "doc2"}),
                ("doc3", {"text": "doc3"}),
            ]
        }
        results = rrf.fuse(result_sets)
        assert len(results) == 3
        assert results[0].item_id == "doc1"
        assert results[0].rank == 0

    def test_multiple_retrieval_methods(self, rrf):
        """Test RRF with multiple retrieval methods."""
        result_sets = {
            "method1": [
                ("doc1", {"text": "doc1"}),
                ("doc2", {"text": "doc2"}),
            ],
            "method2": [
                ("doc2", {"text": "doc2"}),
                ("doc1", {"text": "doc1"}),
            ],
        }
        results = rrf.fuse(result_sets)
        assert len(results) == 2
        # Both methods rank doc1 and doc2 high, should have high RRF scores
        assert results[0].rrf_score > 0

    def test_rrf_score_calculation(self, rrf):
        """Test RRF score formula: 1/(k+rank)."""
        result_sets = {
            "method1": [("doc1", {})],
        }
        results = rrf.fuse(result_sets)
        # Expected: 1/(60+1) = 1/61 ≈ 0.0164
        assert abs(results[0].rrf_score - (1.0 / 61)) < 1e-6

    def test_rrf_consensus_ranking(self, rrf):
        """Test that consensus documents rank higher."""
        result_sets = {
            "method1": [
                ("doc1", {}),
                ("doc2", {}),
                ("doc3", {}),
            ],
            "method2": [
                ("doc1", {}),
                ("doc2", {}),
                ("doc4", {}),
            ],
        }
        results = rrf.fuse(result_sets)
        # doc1 and doc2 appear in both, should rank higher than doc3/doc4
        doc_ids = [r.item_id for r in results[:2]]
        assert "doc1" in doc_ids
        assert "doc2" in doc_ids

    def test_source_ranks_tracking(self, rrf):
        """Test that source method ranks are tracked."""
        result_sets = {
            "method1": [("doc1", {})],
            "method2": [("doc2", {})],
        }
        results = rrf.fuse(result_sets)
        
        doc1_result = [r for r in results if r.item_id == "doc1"][0]
        assert doc1_result.source_ranks["method1"] == 1
        assert doc1_result.source_ranks["method2"] is None

    def test_empty_result_sets(self, rrf):
        """Test RRF with empty result sets."""
        result_sets = {}
        results = rrf.fuse(result_sets)
        assert results == []

    def test_different_k_values(self):
        """Test RRF with different k constants."""
        rrf_k30 = ReciprocalRankFusion(k=30)
        rrf_k100 = ReciprocalRankFusion(k=100)
        
        result_sets = {"method1": [("doc1", {})]}
        
        results_k30 = rrf_k30.fuse(result_sets)
        results_k100 = rrf_k100.fuse(result_sets)
        
        # k=30: 1/31, k=100: 1/101
        assert results_k30[0].rrf_score > results_k100[0].rrf_score


class TestDenseRetriever:
    """Tests for dense retrieval."""

    @pytest.fixture
    def mock_vector_store(self):
        """Create mock vector store."""
        return AsyncMock()

    @pytest.fixture
    def dense_retriever(self, mock_vector_store):
        """Create dense retriever with mock vector store."""
        return DenseRetriever(vector_store=mock_vector_store)

    @pytest.mark.asyncio
    async def test_search_returns_results(self, dense_retriever, mock_vector_store):
        """Test dense search returns ranked results."""
        from app.services.vectorstore.base import SearchResult
        
        mock_vector_store.search = AsyncMock(
            return_value=[
                SearchResult(
                    chunk_id="chunk1",
                    chunk_text="text1",
                    score=0.9,
                    payload={"source": "doc.pdf"},
                ),
                SearchResult(
                    chunk_id="chunk2",
                    chunk_text="text2",
                    score=0.7,
                    payload={"source": "doc.pdf"},
                ),
            ]
        )

        results = await dense_retriever.search([0.1, 0.2, 0.3], top_k=2)
        assert len(results) == 2
        assert all(isinstance(r, DenseResult) for r in results)

    @pytest.mark.asyncio
    async def test_search_respects_top_k(self, dense_retriever, mock_vector_store):
        """Test top_k parameter is passed to vector store."""
        mock_vector_store.search = AsyncMock(return_value=[])
        
        await dense_retriever.search([0.1], top_k=5)
        
        call_args = mock_vector_store.search.call_args
        assert call_args[1]["limit"] == 5

    @pytest.mark.asyncio
    async def test_search_with_threshold(self, dense_retriever, mock_vector_store):
        """Test score threshold is passed to vector store."""
        mock_vector_store.search = AsyncMock(return_value=[])
        
        await dense_retriever.search([0.1], top_k=10, score_threshold=0.5)
        
        call_args = mock_vector_store.search.call_args
        assert call_args[1]["score_threshold"] == 0.5


class TestHybridRetriever:
    """Tests for hybrid retrieval."""

    @pytest.fixture
    def sample_chunks(self):
        """Create sample chunks."""
        metadata = DocumentMetadata(
            file_name="test.pdf",
            document_type="pdf",
        )
        return [
            Chunk(text="Python programming language", metadata=metadata),
            Chunk(text="Machine learning models", metadata=metadata),
            Chunk(text="Deep neural networks", metadata=metadata),
        ]

    @pytest.fixture
    def hybrid_retriever(self, sample_chunks):
        """Create hybrid retriever."""
        bm25_service = BM25Service(chunks=sample_chunks)
        mock_vector_store = AsyncMock()
        dense_retriever = DenseRetriever(vector_store=mock_vector_store)
        config = HybridRetrievalConfig(top_k=10, rrf_k=60)
        return HybridRetriever(bm25_service, dense_retriever, config)

    @pytest.mark.asyncio
    async def test_hybrid_retrieve(self, hybrid_retriever):
        """Test hybrid retrieval with both methods."""
        from app.services.vectorstore.base import SearchResult
        
        # Mock dense results
        hybrid_retriever.dense_retriever.vector_store.search = AsyncMock(
            return_value=[
                SearchResult(
                    chunk_id="chunk1",
                    chunk_text="Python programming",
                    score=0.9,
                    payload={},
                ),
            ]
        )

        results = await hybrid_retriever.retrieve(
            query="python",
            query_embedding=[0.1, 0.2, 0.3],
            top_k=5,
        )

        assert len(results) > 0
        assert all(isinstance(r, RRFResult) for r in results)

    @pytest.mark.asyncio
    async def test_hybrid_respects_top_k(self, hybrid_retriever):
        """Test top_k limit is respected."""
        hybrid_retriever.dense_retriever.vector_store.search = AsyncMock(
            return_value=[]
        )

        results = await hybrid_retriever.retrieve(
            query="test",
            query_embedding=[0.1],
            top_k=3,
        )

        assert len(results) <= 3

    @pytest.mark.asyncio
    async def test_rrf_combines_methods(self, hybrid_retriever):
        """Test that RRF combines both retrieval methods."""
        from app.services.vectorstore.base import SearchResult
        
        # Mock dense results different from BM25
        hybrid_retriever.dense_retriever.vector_store.search = AsyncMock(
            return_value=[
                SearchResult(
                    chunk_id="chunk3",
                    chunk_text="Deep neural networks",
                    score=0.85,
                    payload={},
                ),
            ]
        )

        results = await hybrid_retriever.retrieve(
            query="python machine learning",
            query_embedding=[0.1, 0.2, 0.3],
        )

        # Results should combine both BM25 and dense retrieval
        assert len(results) > 0


class TestIntegration:
    """Integration tests for complete retrieval flow."""

    @pytest.mark.asyncio
    async def test_end_to_end_hybrid_retrieval(self):
        """Test complete hybrid retrieval pipeline."""
        metadata = DocumentMetadata(
            file_name="test.pdf",
            document_type="pdf",
        )
        chunks = [
            Chunk(text="Artificial intelligence and machine learning", metadata=metadata),
            Chunk(text="Deep learning neural networks", metadata=metadata),
            Chunk(text="Natural language processing models", metadata=metadata),
            Chunk(text="Computer vision image recognition", metadata=metadata),
        ]

        # Setup services
        bm25_service = BM25Service(chunks=chunks)
        mock_vector_store = AsyncMock()
        dense_retriever = DenseRetriever(vector_store=mock_vector_store)
        
        mock_vector_store.search = AsyncMock(
            return_value=[
                MagicMock(
                    chunk_id="chunk4",
                    chunk_text="Computer vision image recognition",
                    score=0.88,
                    payload={},
                ),
            ]
        )

        config = HybridRetrievalConfig(top_k=5)
        hybrid = HybridRetriever(bm25_service, dense_retriever, config)

        # Perform search
        results = await hybrid.retrieve(
            query="machine learning deep neural",
            query_embedding=[0.1] * 10,
        )

        # Verify results
        assert len(results) > 0
        assert all(isinstance(r, RRFResult) for r in results)
        assert results[0].rank == 0
        assert all(results[i].rank == i for i in range(len(results)))

