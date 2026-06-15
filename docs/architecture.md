# Architecture

DocuLens is planned as a modular document intelligence platform.

## Layers

- Frontend: React + Vite user interface for uploads, document status, and chat.
- Backend API: FastAPI service exposing versioned HTTP contracts.
- Ingestion: File validation, parsing, chunking, embedding, and indexing.
- Retrieval: Hybrid search using Qdrant vector retrieval and BM25 keyword retrieval.
- Fusion: Reciprocal Rank Fusion to merge retriever outputs.
- Generation: OpenAI GPT-4o-mini answer generation with citations.
- Evaluation: RAGAS metrics and regression reports.

This document is a placeholder for production architecture decisions.

