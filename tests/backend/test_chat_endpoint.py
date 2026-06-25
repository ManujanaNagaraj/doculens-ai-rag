"""Tests for retrieval-first query endpoints and RAG pipeline behavior."""

from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_rag_pipeline
from app.core.config import Settings
from app.main import create_app
from app.schemas.chat import ChatRequest, ChatResponse, SourceCitation
from app.schemas.document import Chunk, DocumentMetadata
from app.services.gpt_service import (
    GPTServiceConnectionError,
    GPTServiceStatusError,
    GPTServiceTimeoutError,
)
from app.services.prompt_builder import PromptBuilder, RetrievedChunk
from app.services.rag_pipeline import MISSING_CONTEXT_ANSWER, RAGPipeline
from app.services.retrieval import RRFResult


class FakeEndpointPipeline:
    """Pipeline fake used through FastAPI dependency overrides."""

    def __init__(self, response: ChatResponse | None = None, error: Exception | None = None):
        self.response = response or ChatResponse(
            answer="Machine learning learns from data.\n\nSources:\n* AI_Book.pdf (Page 12)",
            sources=[SourceCitation(source="AI_Book.pdf", page=12)],
            retrieval_count=1,
            model="gpt-4o-mini",
        )
        self.error = error
        self.calls: list[dict] = []

    async def answer_question(
        self,
        query: str,
        top_k: int,
        temperature: float,
        max_tokens: int,
    ) -> ChatResponse:
        """Record endpoint arguments and return a configured response."""

        self.calls.append(
            {
                "query": query,
                "top_k": top_k,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        )
        if self.error:
            raise self.error
        return self.response

    async def answer_question_stream(
        self,
        query: str,
        top_k: int,
        temperature: float,
        max_tokens: int,
    ) -> AsyncIterator[str]:
        """Yield a deterministic streaming response."""

        self.calls.append(
            {
                "query": query,
                "top_k": top_k,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        )
        yield "Machine learning learns from data."
        yield "\n\nSources:\n* AI_Book.pdf (Page 12)"
        yield '\n__SOURCES__\n{"sources":[{"source":"AI_Book.pdf","page":12}]}'


@pytest.fixture
def app():
    """Create a test application with clean dependency overrides."""

    test_app = create_app()
    yield test_app
    test_app.dependency_overrides.clear()


@pytest.fixture
def client(app):
    """Create a test client."""

    return TestClient(app)


def override_pipeline(app, pipeline: FakeEndpointPipeline) -> None:
    """Install a RAG pipeline dependency override."""

    app.dependency_overrides[get_rag_pipeline] = lambda: pipeline


class TestQueryEndpoint:
    """Tests for query endpoints using FastAPI dependency overrides."""

    def test_successful_query(self, app, client):
        """Endpoint should call the pipeline and return grounded answers."""

        pipeline = FakeEndpointPipeline()
        override_pipeline(app, pipeline)

        response = client.post(
            "/api/v1/query",
            json={
                "query": "What is machine learning?",
                "top_k": 5,
                "temperature": 0.2,
                "max_tokens": 512,
            },
        )

        assert response.status_code == 200
        assert response.json()["sources"][0]["source"] == "AI_Book.pdf"
        assert pipeline.calls[0]["top_k"] == 5

    def test_empty_retrieval_response(self, app, client):
        """Endpoint should preserve the no-context answer from the pipeline."""

        pipeline = FakeEndpointPipeline(
            response=ChatResponse(
                answer=MISSING_CONTEXT_ANSWER,
                sources=[],
                retrieval_count=0,
                model="gpt-4o-mini",
            )
        )
        override_pipeline(app, pipeline)

        response = client.post("/api/v1/query", json={"query": "Missing?", "top_k": 3})

        assert response.status_code == 200
        assert response.json()["answer"] == MISSING_CONTEXT_ANSWER
        assert response.json()["retrieval_count"] == 0

    def test_openai_failure_maps_to_bad_gateway(self, app, client):
        """OpenAI API failures should map to a controlled HTTP response."""

        pipeline = FakeEndpointPipeline(error=GPTServiceStatusError("OpenAI failed"))
        override_pipeline(app, pipeline)

        response = client.post("/api/v1/query", json={"query": "What is AI?"})

        assert response.status_code == 502

    def test_timeout_maps_to_gateway_timeout(self, app, client):
        """OpenAI timeouts should return HTTP 504."""

        pipeline = FakeEndpointPipeline(error=GPTServiceTimeoutError("Timed out"))
        override_pipeline(app, pipeline)

        response = client.post("/api/v1/query", json={"query": "What is AI?"})

        assert response.status_code == 504

    def test_streaming_endpoint(self, app, client):
        """Streaming endpoint should return streamed answer and source data."""

        pipeline = FakeEndpointPipeline()
        override_pipeline(app, pipeline)

        response = client.post("/api/v1/query/stream", json={"query": "Stream?", "top_k": 2})

        assert response.status_code == 200
        assert "Machine learning learns from data." in response.text
        assert "__SOURCES__" in response.text
        assert pipeline.calls[0]["top_k"] == 2

    def test_validation_missing_query(self, client):
        """FastAPI should reject missing query bodies."""

        response = client.post("/api/v1/query", json={"top_k": 5})

        assert response.status_code == 422


class TestPromptBuilder:
    """Tests for the PromptBuilder service."""

    def test_system_prompt_includes_grounding_rules(self):
        prompt = PromptBuilder.build_system_prompt()

        assert "ONLY answer" in prompt
        assert "hallucinate" in prompt.lower()
        assert "cite" in prompt.lower()

    def test_format_chunk_with_page(self):
        chunk = RetrievedChunk("Sample text content", "test.pdf", 0, page=5)

        formatted = PromptBuilder.format_chunk_with_source(chunk, 0)

        assert "test.pdf" in formatted
        assert "Page 5" in formatted
        assert "Sample text content" in formatted

    def test_extract_citations_unique(self):
        chunks = [
            RetrievedChunk("Chunk 1", "doc.pdf", 0, page=1),
            RetrievedChunk("Chunk 2", "doc.pdf", 1, page=1),
            RetrievedChunk("Chunk 3", "doc.pdf", 2, page=2),
        ]

        citations = PromptBuilder.extract_citations_from_chunks(chunks)

        assert len(citations) == 2


class TestChatSchemas:
    """Tests for request and response schemas."""

    def test_chat_request_defaults(self):
        request = ChatRequest(query="What is AI?")

        assert request.top_k == 5
        assert request.temperature == 0.7
        assert request.max_tokens == 1024

    def test_chat_request_validation_top_k_range(self):
        with pytest.raises(ValueError):
            ChatRequest(query="Test", top_k=0)

        with pytest.raises(ValueError):
            ChatRequest(query="Test", top_k=21)

    def test_source_citation_optional_fields(self):
        citation = SourceCitation(source="document.pdf")

        assert citation.page is None
        assert citation.slide is None


@pytest.mark.asyncio
class TestRAGPipeline:
    """Tests for retrieval-first RAG pipeline behavior."""

    @pytest.fixture
    def settings(self):
        return Settings(openai_api_key="test-key")

    @pytest.fixture
    def chunk_result(self):
        metadata = DocumentMetadata(
            file_name="AI_Book.pdf",
            document_type="pdf",
            page_number=12,
        )
        chunk = Chunk(
            text="Machine learning enables systems to learn from data.",
            metadata=metadata,
        )
        return RRFResult(
            rank=0,
            item_id="chunk-1",
            rrf_score=0.1,
            data=chunk,
            source_ranks={"bm25": 1, "dense": None},
        )

    async def test_pipeline_uses_hybrid_retriever_before_gpt(self, settings, chunk_result):
        gpt_service = AsyncMock()
        gpt_service.model = "gpt-4o-mini"
        gpt_service.generate_response = AsyncMock(return_value="Machine learning learns.")
        embedding_service = AsyncMock()
        embedding_service.embed_text = AsyncMock(return_value=[0.1, 0.2])
        hybrid_retriever = AsyncMock()
        hybrid_retriever.retrieve = AsyncMock(return_value=[chunk_result])

        pipeline = RAGPipeline(
            settings=settings,
            gpt_service=gpt_service,
            embedding_service=embedding_service,
            hybrid_retriever=hybrid_retriever,
        )

        response = await pipeline.answer_question("What is ML?", top_k=4)

        embedding_service.embed_text.assert_awaited_once_with("What is ML?")
        hybrid_retriever.retrieve.assert_awaited_once_with(
            query="What is ML?",
            query_embedding=[0.1, 0.2],
            top_k=4,
        )
        gpt_service.generate_response.assert_awaited_once()
        assert response.retrieval_count == 1
        assert response.sources[0].source == "AI_Book.pdf"
        assert "Sources:" in response.answer

    async def test_pipeline_never_calls_gpt_without_retrieval(self, settings):
        gpt_service = AsyncMock()
        gpt_service.model = "gpt-4o-mini"
        gpt_service.generate_response = AsyncMock()
        embedding_service = AsyncMock()
        embedding_service.embed_text = AsyncMock(return_value=[0.1])
        hybrid_retriever = AsyncMock()
        hybrid_retriever.retrieve = AsyncMock(return_value=[])

        pipeline = RAGPipeline(
            settings=settings,
            gpt_service=gpt_service,
            embedding_service=embedding_service,
            hybrid_retriever=hybrid_retriever,
        )

        response = await pipeline.answer_question("Unknown?", top_k=5)

        assert response.answer == MISSING_CONTEXT_ANSWER
        assert response.retrieval_count == 0
        gpt_service.generate_response.assert_not_called()

    async def test_pipeline_propagates_openai_failure(self, settings, chunk_result):
        gpt_service = AsyncMock()
        gpt_service.model = "gpt-4o-mini"
        gpt_service.generate_response = AsyncMock(
            side_effect=GPTServiceConnectionError("No connection")
        )
        embedding_service = AsyncMock()
        embedding_service.embed_text = AsyncMock(return_value=[0.1])
        hybrid_retriever = AsyncMock()
        hybrid_retriever.retrieve = AsyncMock(return_value=[chunk_result])

        pipeline = RAGPipeline(
            settings=settings,
            gpt_service=gpt_service,
            embedding_service=embedding_service,
            hybrid_retriever=hybrid_retriever,
        )

        with pytest.raises(GPTServiceConnectionError):
            await pipeline.answer_question("What is ML?", top_k=1)

    async def test_streaming_pipeline_outputs_sources(self, settings, chunk_result):
        async def stream_response(*args, **kwargs):
            yield "Machine learning learns."

        gpt_service = AsyncMock()
        gpt_service.model = "gpt-4o-mini"
        gpt_service.generate_response_stream = stream_response
        embedding_service = AsyncMock()
        embedding_service.embed_text = AsyncMock(return_value=[0.1])
        hybrid_retriever = AsyncMock()
        hybrid_retriever.retrieve = AsyncMock(return_value=[chunk_result])

        pipeline = RAGPipeline(
            settings=settings,
            gpt_service=gpt_service,
            embedding_service=embedding_service,
            hybrid_retriever=hybrid_retriever,
        )

        streamed = [
            item async for item in pipeline.answer_question_stream("What is ML?", top_k=1)
        ]

        assert any("Sources:" in item for item in streamed)
        assert any("__SOURCES__" in item for item in streamed)
