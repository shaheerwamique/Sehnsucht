# Traceability Matrix Agent

AI-powered support investigation platform using RAG, semantic search, and guarded workflows.

## Quick Start

### Prerequisites
- Python 3.12+
- UV package manager
- Node.js 18+ (for frontend)

### Installation & Setup

1. **Clone and install dependencies:**
   ```bash
   cd /Users/shaheerwamique/Projects/Agent\ Use\ Case
   uv install
   ```

2. **Set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env and set:
   # - OPENAI_API_KEY (optional, for LLM features)
   # - TAVILY_API_KEY (optional, for web research)
   ```

3. **Start the backend:**
   ```bash
   uv run
   ```
   Backend runs on `http://localhost:8000`

4. **Frontend (optional):**
   ```bash
   cd frontend
   npm install
   npm start
   ```
   Frontend runs on `http://localhost:3000`

## Project Structure

```
backend/
  app/
    main.py              # FastAPI entry point
    api/
      routes.py          # API endpoints
    core/
      config.py          # Pydantic v2 settings
      logging.py         # Logging setup
    services/
      embeddings.py      # Sentence-transformers
      vector_store.py    # FAISS + Chroma
      langgraph_workflow.py  # LangGraph-like nodes
      guardrails_service.py  # Input/output validation
      tavily_service.py   # Web research
      llm_provider.py     # LLM abstraction (OpenAI optional)
      ingestion.py        # Vector store ingestion
    models/
      schemas.py         # Pydantic models
    utils/
      pdf_ingest.py      # pypdf + pymupdf extraction
      excel_ingest.py    # Test case ingestion
      code_ingest.py     # Repository code chunking
  guardrails/
    rails.yml           # Guardrails rules (input/output validation, PII redaction)
  scripts/
    run_ingest.py       # Ingestion runner CLI

frontend/
  src/
    App.jsx             # Main app component
    pages/
      Dashboard.jsx     # Investigation dashboard
  public/
    index.html          # React entry point
  package.json

data/
  tickets.json          # Sample historical tickets
  testcases.json        # Sample test cases
  sample_code.py        # Sample code for ingestion testing

tests/
  test_embeddings.py    # Embeddings service tests
  test_guardrails.py    # Guardrails validation tests
  test_api_routes.py    # API integration tests

docs/
  EXPLAIN.md            # Detailed explanation of components
  NODEJS_TYPESCRIPT_EQUIVALENT.md  # Node.js alternative packages
  architecture.mmd      # Architecture diagram

Dockerfile
docker-compose.yml
pyproject.toml
.env.example
README.md
```

## Features

- **Classifier Node**: Embed queries, search historical tickets/testcases/PDFs, classify issue type
- **Re-ranker Node**: LLM-backed re-ranking of top ticket matches
- **Ticket Analyzer**: Extract summaries and root cause hints from historical tickets
- **Code Analyzer**: Search source code repository
- **Root Cause Reasoner**: Synthesize root cause from request + code + tickets
- **Fix Recommender**: Propose remediation steps and candidate files
- **Traceability Mapper**: Link tests to run and tests to create
- **Response Synthesizer**: Generate comprehensive analysis response
- **Guardrails**: Input injection detection, PII redaction, output schema validation
- **Tavily Integration**: Optional web research when confidence is low
- **Vector Stores**: FAISS (default) or Chroma
- **Embeddings**: sentence-transformers `all-MiniLM-L6-v2` (384-dim)
- **Ingestion**: Tickets (JSON), Test Cases (Excel), PDFs, Source Code
- **Text Splitting**: langchain-text-splitters with fallbacks

## Running Tests

```bash
# Run all tests
pytest -v

# Run specific test file
pytest tests/test_embeddings.py -v

# Run with coverage
pytest --cov=backend tests/
```

## Ingestion: Load Sample Data

### Ingest Tickets
```bash
python backend/scripts/run_ingest.py --tickets data/tickets.json
```

### Ingest Test Cases
```bash
python backend/scripts/run_ingest.py --testcases data/testcases.json
```

### Ingest Repository Code
```bash
python backend/scripts/run_ingest.py --repo /path/to/repo
```

### All at once
```bash
python backend/scripts/run_ingest.py \
  --tickets data/tickets.json \
  --testcases data/testcases.json \
  --repo /path/to/repo
```

After ingestion, vector stores are created in `./vector_store/`.

## API Examples

### Health Check
```bash
curl http://localhost:8000/health
```

### Analyze a Request
```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req-001",
    "request_text": "Application crashes on mobile Safari during login"
  }'
```

**Response:**
```json
{
  "classification": "existing|new|fallback",
  "confidence": 0.85,
  "similar_tickets": [...],
  "root_cause": "...",
  "solution_summary": "...",
  "code_recommendations": [...],
  "tests_to_run": [...],
  "tests_to_create": [...],
  "references": [...]
}
```

### Upload Tickets
```bash
curl -X POST http://localhost:8000/api/upload/tickets \
  -H "Content-Type: application/json" \
  -d '{"source_path": "data/tickets.json"}'
```

### Status
```bash
curl http://localhost:8000/api/status
```

## Docker Deployment

### Build & Run
```bash
docker-compose up --build
```

Backend runs on `http://localhost:8000`

### Production Build
```bash
docker build -t traceability-agent:latest .
docker run -p 8000:8000 \
  -e OPENAI_API_KEY=sk-... \
  -e TAVILY_API_KEY=tvly-... \
  traceability-agent:latest
```

## Environment Variables

See `.env.example`:
```
APP_MODE=development|production
EMBEDDING_MODEL=all-MiniLM-L6-v2
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
TAVILY_API_KEY=tvly-...
TICKET_SIMILARITY_THRESHOLD=0.8
NEW_ISSUE_THRESHOLD=0.5
```

## Configuration

- `backend/app/core/config.py`: Pydantic v2 BaseSettings
- `backend/guardrails/rails.yml`: Input/output validation rules, PII redaction patterns
- `pyproject.toml`: UV-managed dependencies

## Documentation

- [Detailed Explanation](docs/EXPLAIN.md): Component mapping to packages
- [Node.js/TypeScript Alternatives](docs/NODEJS_TYPESCRIPT_EQUIVALENT.md): Build same project in Node.js

## Validation & Issues Fixed

### Python Project Validation ✅

- ✅ Added missing `__init__.py` files for proper package imports
- ✅ Updated Pydantic v2 syntax (BaseSettings, ConfigDict, validation_alias)
- ✅ Added `pydantic-settings` to dependencies
- ✅ Fixed vector store initialization (better error handling)
- ✅ Added sample data (tickets.json, testcases.json, sample_code.py)
- ✅ Created frontend entry point (index.html, index.jsx, index.css)
- ✅ Added comprehensive error handling & logging
- ✅ Added test suite (unit & integration tests with pytest)
- ✅ All 15+ required packages integrated and documented

## Known Limitations

- **LLM Integration**: Requires `OPENAI_API_KEY` for full LLM features (re-ranking, analysis, reasoning). Without it, workflow uses heuristics.
- **Guardrails**: Loads guardrails YAML if available; falls back to basic validation.
- **Chroma**: Optional; code uses FAISS by default.
- **PDF Handling**: Supports pypdf and pymupdf; text extraction quality depends on PDF structure.

## Next Steps (Production Readiness)

1. **Wire LLM Provider**: Set `OPENAI_API_KEY` and `OPENAI_MODEL` to enable LLM-driven features
2. **Harden Guardrails**: Review and expand PII patterns and validation rules
3. **Add CI/CD**: GitHub Actions or similar for automated testing & deployment
4. **Scale Vector Store**: Consider managed Chroma or cloud FAISS for production
5. **Frontend Polish**: Expand Upload Center, Results Panel, KB Management pages
6. **Monitoring**: Add observability (logging, metrics, tracing)
7. **Security**: Implement auth, rate limiting, encryption for sensitive data

## Support

For detailed architecture explanation, see [EXPLAIN.md](docs/EXPLAIN.md).

For Node.js/TypeScript equivalents, see [NODEJS_TYPESCRIPT_EQUIVALENT.md](docs/NODEJS_TYPESCRIPT_EQUIVALENT.md).
