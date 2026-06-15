# DocuLens

DocuLens is an AI-powered document intelligence platform for uploading PDF, DOCX, PPTX, and TXT files and asking questions using Hybrid Retrieval-Augmented Generation (RAG).

This repository currently contains a production-ready scaffold only. Business logic is intentionally not implemented yet.

## Planned Stack

- FastAPI backend
- React + Vite frontend
- Tailwind CSS
- OpenAI GPT-4o-mini
- OpenAI text-embedding-3-small
- Qdrant vector database
- BM25 keyword retrieval
- Reciprocal Rank Fusion (RRF)
- RAGAS evaluation
- Docker
- GitHub Actions CI/CD

## Repository Structure

```text
.
├── backend/              # FastAPI application, API routes, services, data models, and infrastructure adapters
├── frontend/             # React + Vite client application and UI modules
├── evaluation/           # RAGAS evaluation datasets, runners, and metric configuration
├── tests/                # Backend, frontend, integration, and evaluation test placeholders
├── docs/                 # Architecture, API, deployment, and operations documentation
├── docker/               # Container support files such as nginx and service configuration
├── .github/workflows/    # CI/CD workflow definitions
├── docker-compose.yml    # Local multi-service orchestration
└── .env.example          # Root environment variable template
```

## Getting Started

This scaffold is ready for incremental implementation. Copy the relevant `.env.example` files before local development and fill in secrets through your preferred secret manager.

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

## Development Notes

- Backend modules contain placeholders and comments describing their intended purpose.
- Frontend modules define the intended UI architecture without implementing product behavior.
- Docker and CI files are placeholders designed to be completed as implementation matures.
- Tests and evaluation folders are structured to grow alongside production features.

