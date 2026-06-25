"""API dependency definitions.

FastAPI dependencies are centralized here so route modules can receive shared
runtime objects, such as settings, without importing global state directly.
"""

from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.evaluation.service import EvaluationService
from app.services.embeddings import EmbeddingService, OpenAIEmbeddingService
from app.services.gpt_service import GPTService
from app.services.rag_pipeline import RAGPipeline
from app.services.retrieval import (
    BM25Service,
    DenseRetriever,
    HybridRetrievalConfig,
    HybridRetriever,
)
from app.services.vectorstore import QdrantVectorStore, VectorStore


def get_app_settings() -> Settings:
    """Expose cached settings through FastAPI dependency injection."""

    return get_settings()


def get_gpt_service(settings: Annotated[Settings, Depends(get_app_settings)]) -> GPTService:
    """Create and expose a GPT service instance.

    Args:
        settings: Application settings (injected).

    Returns:
        GPT service instance.

    Raises:
        ValueError: If OpenAI API key is not configured.
    """
    return GPTService(settings)


def get_embedding_service(
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> EmbeddingService:
    """Create the query embedding service used by hybrid retrieval."""

    return OpenAIEmbeddingService(settings)


def get_vector_store(
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> VectorStore:
    """Create the vector store adapter for dense retrieval."""

    return QdrantVectorStore.from_settings(settings)


def get_bm25_service() -> BM25Service:
    """Expose the BM25 service.

    The ingestion/indexing layer is responsible for populating this corpus. The
    query pipeline still calls it through HybridRetriever so retrieval remains
    first-class and replaceable in tests.
    """

    return BM25Service()


def get_hybrid_retriever(
    settings: Annotated[Settings, Depends(get_app_settings)],
    bm25_service: Annotated[BM25Service, Depends(get_bm25_service)],
    vector_store: Annotated[VectorStore, Depends(get_vector_store)],
) -> HybridRetriever:
    """Create the hybrid retriever from sparse and dense retrieval services."""

    dense_retriever = DenseRetriever(vector_store)
    config = HybridRetrievalConfig(
        top_k=settings.retrieval_top_k,
        rrf_k=settings.rrf_k,
    )
    return HybridRetriever(bm25_service, dense_retriever, config)


def get_rag_pipeline(
    settings: Annotated[Settings, Depends(get_app_settings)],
    gpt_service: Annotated[GPTService, Depends(get_gpt_service)],
    embedding_service: Annotated[EmbeddingService, Depends(get_embedding_service)],
    hybrid_retriever: Annotated[HybridRetriever, Depends(get_hybrid_retriever)],
) -> RAGPipeline:
    """Create and expose a RAG pipeline instance.

    Args:
        settings: Application settings (injected).
        gpt_service: GPT service instance (injected).

    Returns:
        RAG pipeline instance.
    """
    return RAGPipeline(
        settings=settings,
        gpt_service=gpt_service,
        embedding_service=embedding_service,
        hybrid_retriever=hybrid_retriever,
    )


def get_evaluation_service() -> EvaluationService:
    """Create the reusable evaluation service."""

    return EvaluationService()


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
GPTServiceDep = Annotated[GPTService, Depends(get_gpt_service)]
RAGPipelineDep = Annotated[RAGPipeline, Depends(get_rag_pipeline)]
EvaluationServiceDep = Annotated[EvaluationService, Depends(get_evaluation_service)]
