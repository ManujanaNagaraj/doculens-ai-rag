"""Retrieval services combining dense and sparse search.

This package exposes BM25 keyword retrieval, dense vector retrieval, RRF
ranking, and the HybridRetriever orchestration used by the RAG pipeline.
"""

from app.services.retrieval.bm25_service import BM25Result, BM25Service
from app.services.retrieval.dense_retriever import DenseResult, DenseRetriever
from app.services.retrieval.hybrid_retriever import HybridRetriever, HybridRetrievalConfig
from app.services.retrieval.rrf import RRFResult, ReciprocalRankFusion

__all__ = [
    "BM25Result",
    "BM25Service",
    "DenseResult",
    "DenseRetriever",
    "HybridRetriever",
    "HybridRetrievalConfig",
    "RRFResult",
    "ReciprocalRankFusion",
]
