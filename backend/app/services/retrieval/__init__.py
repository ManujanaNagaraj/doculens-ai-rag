"""Retrieval services combining dense and sparse search.

Provides:
- BM25Service: Sparse keyword-based retrieval
- DenseRetriever: Semantic vector search
- ReciprocalRankFusion: Result set fusion
- HybridRetriever: Combined hybrid search
"""

from app.services.retrieval.bm25_service import BM25Result, BM25Service
from app.services.retrieval.dense_retriever import DenseResult, DenseRetriever
from app.services.retrieval.hybrid_retriever import HybridRetriever, HybridRetrievalConfig
from app.services.retrieval.rrf import ReciprocalRankFusion, RRFResult

__all__ = [
    "BM25Service",
    "BM25Result",
    "DenseRetriever",
    "DenseResult",
    "ReciprocalRankFusion",
    "RRFResult",
    "HybridRetriever",
    "HybridRetrievalConfig",
]
