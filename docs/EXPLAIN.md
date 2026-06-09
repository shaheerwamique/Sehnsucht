# Traceability Matrix Agent — Explanation

This document explains the project layout, how components are created, and where the requested packages are used.

## Overview

The application helps investigate support requests by combining semantic search over historical tickets, testcases, knowledge base PDFs, and source code, and synthesizing recommendations.

## Key components

- `backend/` — FastAPI application and service layers.
- `frontend/` — React UI scaffold.
- `vector_store/` — persisted FAISS indexes (and optional Chroma).

## How components map to required packages

- `pypdf` and `pymupdf`: PDF extraction implemented in `backend/app/utils/pdf_ingest.py`.
- `sentence-transformers` + `all-MiniLM-L6-v2`: embeddings via `backend/app/services/embeddings.py`.
- `faiss-cpu`: FAISS-backed vector store in `backend/app/services/vector_store.py` (`FaissStore`).
- `chromadb`: optional `ChromaStore` wrapper included in `backend/app/services/vector_store.py`.
- `tavily-python`: wrapped in `backend/app/services/tavily_service.py` for optional web research.
- `guardrails-ai`: basic YAML created in `backend/guardrails/rails.yml` and loaded in `backend/app/services/guardrails_service.py` if available; fallback validations present.
- `fastapi`, `uvicorn`: app entry in `backend/app/main.py` and run via `uv run`/Docker.
- `pydantic v2`: models in `backend/app/models/schemas.py` and settings in `backend/app/core/config.py`.
- `langgraph`: workflow implemented as a LangGraph-like `TraceabilityWorkflow` in `backend/app/services/langgraph_workflow.py`; can be migrated to actual `langgraph` objects when desired.
- `langchain-text-splitters`: code includes hooks/fallbacks in utils to use splitters for production-grade chunking.
- `python-dotenv`: `.env` support via `pydantic` settings.
- `pandas` + `openpyxl`: test-case ingestion in `backend/app/utils/excel_ingest.py`.
- `numpy`: used broadly for vectors.

## Running locally

1. Copy `.env.example` to `.env` and set keys (e.g., `OPENAI_API_KEY` to enable LLMs).
2. Install via UV: `uv install`.
3. Start backend: `uv run`.

## Next steps to finish production readiness

- Wire a concrete LLM provider (OpenAI or internal LLM) and secure keys.
- Replace workflow skeleton with `langgraph` nodes if you want visual orchestration.
- Harden `guardrails` rules and enable LLM-based checks.
- Add more comprehensive tests and CI.
