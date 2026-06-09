# AI Module - Independent Traceability Pipeline

This `ai/` module contains the complete machine learning/AI pipeline for the Traceability Matrix system. It is **completely independent** of the FastAPI backend and can be used as a standalone library.

## Quick Start

### 1. Install Dependencies

From the project root:
```bash
uv install
```

### 2. View Architecture

Read the detailed architecture documentation:
```bash
cat ai/ARCHITECTURE.md
```

The architecture includes:
- **Complete pipeline flow diagram** showing data sources → ingestion → embedding → retrieval → analysis
- **Library mapping by layer** (which library is used for what)
- **Guardrails flow diagram** (input validation, processing, output sanitization)
- **Data structure flow** (what data flows between layers)

### 3. Run Standalone Analysis

```bash
# Run demo with no data
uv run python ai/pipeline.py

# Analyze a specific query
uv run python ai/pipeline.py "Login authentication failing for enterprise users"
```

### 4. Use as a Library

```python
from ai.pipeline import TraceabilityPipeline

# Create pipeline
pipeline = TraceabilityPipeline()

# Ingest data (optional - uses existing if available)
docs = pipeline.ingest_data(
    tickets_json="data/tickets.json",
    testcases_xlsx="data/testcases.xlsx",
    pdfs=["docs/requirements.pdf"],
    repo_path="./backend",
)

# Index documents (creates vector embeddings)
pipeline.index_documents(docs)

# Analyze a query
result = pipeline.analyze("Login authentication failing")
print(result)
```

---

## Layer Architecture

The pipeline is organized into **10 independent layers**:

### 1. **Ingestion Layer** (`ai/ingestion/sources.py`)
- **TicketIngestor**: Load historical tickets from JSON
- **TestCaseIngestor**: Parse test cases from Excel (pandas + openpyxl)
- **PDFIngestor**: Extract text from PDFs (pypdf + pymupdf)
- **CodeRepositoryIngestor**: Crawl source code (os + language detection)

```python
from ai.ingestion.sources import TicketIngestor
ingestor = TicketIngestor()
tickets = ingestor.load("data/tickets.json")
```

**Output**: Raw documents with text and metadata

---

### 2. **Transformation Layer** (`ai/transformation/transformer.py`)
- Normalize data to canonical schema
- Add metadata (timestamps, source tracking, provenance)
- Clean text encoding

**Input**: Raw documents from ingestion
**Output**: Canonical documents with consistent structure

```python
from ai.transformation.transformer import DocumentTransformer
transformer = DocumentTransformer()
canonical = transformer.transform_tickets(raw_tickets)
```

**Schema**:
```python
{
    "id": str,
    "title": str,
    "content": str,           # Combined text for processing
    "source": str,            # historical_tickets, source_code_repository, etc.
    "ingested_at": datetime,
    "metadata": {}            # Additional fields
}
```

---

### 3. **Chunking Layer** (`ai/chunking/chunker.py`)
- Split long documents into overlapping semantic chunks
- Uses `langchain-text-splitters` with fallback

**Chunking strategies**:
- **Recursive splitting** (documents): 400-800 chars with 150 overlap
- **Token-based splitting** (code): 600-1200 token chunks

```python
from ai.chunking.chunker import DocumentChunker
chunker = DocumentChunker()
chunks = chunker.chunk_document(canonical_doc)
```

**Output**: Chunks with metadata and chunk indices

---

### 4. **Embedding Layer** (`ai/embedding/embedder.py`)
- Convert text to dense vector embeddings
- Model: **all-MiniLM-L6-v2** (384-dimensional)
- Library: `sentence-transformers`

```python
from ai.embedding.embedder import get_embedding_service
embeddings_svc = get_embedding_service()
vectors = embeddings_svc.embed_texts(["text1", "text2"])  # (2, 384)
```

**Output**: NumPy arrays of shape (n_texts, 384)

---

### 5. **Vector Store Layer** (`ai/vectorstore/store.py`)
- Persist and retrieve embeddings
- Primary: **FAISS** (faiss-cpu, IndexFlatL2)
- Alternative: **Chroma** (chromadb, optional)

```python
from ai.vectorstore.store import create_vectorstore
store = create_vectorstore("faiss", dim=384, path="./data/tickets_store")
store.add(vectors, metadata_list, id_list)
results = store.search(query_vector, top_k=5)
```

**Output**: Similarity search results with scores (0-1)

---

### 6. **Retrieval Layer** (`ai/retrieval/retriever.py`)
- Search across multiple vector stores
- Multi-store orchestration (tickets, code, PDFs, testcases)
- Re-ranking by similarity

```python
from ai.retrieval.retriever import RetrieverService
retriever = RetrieverService(stores_dict, threshold=0.5)
results = retriever.search("database timeout issue", top_k=5)
# Returns: {tickets: [...], code: [...], pdfs: [...], testcases: [...]}
```

---

### 7. **Guardrails Layer** (`ai/guardrails/validators.py`)
- **Input validation**: SQL injection, script injection detection
- **PII detection**: SSN, credit card, API keys (alert, don't block by default)
- **Output validation**: Schema enforcement, PII redaction

**Input Validation**:
```python
from ai.guardrails.validators import InputValidator
validator = InputValidator()
result = validator.validate("user query here")
# Returns: {valid: bool, reason: str, pii_detected: List}
```

**Output Sanitization**:
```python
from ai.guardrails.validators import OutputValidator
validator = OutputValidator()
result = validator.validate(analysis_output, redact=True)
# Replaces SSN → [REDACTED], CC → [REDACTED], etc.
```

**Guardrails Flow**:
1. INPUT: Check length, SQL/script patterns, detect PII
2. PROCESS: (pass to next layer)
3. OUTPUT: Validate schema, redact sensitive data
4. RETURN: Sanitized result

---

### 8. **Reasoning Layer** (`ai/reasoning/reasoner.py`)
- LLM-based synthesis (optional OpenAI integration)
- Root cause analysis
- Remediation recommendations
- Fallback to heuristic analysis if LLM unavailable

*Placeholder - to be implemented*

---

### 9. **Workflow Layer** (`ai/workflow/orchestrator.py`)
- Node orchestration (7 nodes from LangGraph design)
- State machine for multi-step reasoning
- Async execution

*Placeholder - to be implemented*

---

### 10. **Research Layer** (`ai/research/research.py`)
- Web research via Tavily API (if `TAVILY_API_KEY` set)
- Gather documentation and release notes when confidence low

*Placeholder - to be implemented*

---

## Configuration

Environment variables (set in `.env`):

```bash
# Embedding model
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Vector store
VECTOR_STORE_TYPE=faiss          # or "chroma"
VECTOR_STORE_PATH=./data/vector_stores

# Retrieval thresholds
SIMILARITY_THRESHOLD=0.5
TOP_K_RESULTS=5

# Optional: LLM
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4

# Optional: Web research
TAVILY_API_KEY=...

# Guardrails
ENABLE_PII_REDACTION=true
GUARDRAILS_YAML=./ai/guardrails/rails.yml
```

---

## Data Flow Example

```
User Query
  ↓
[InputValidator] - Check for malicious patterns, alert on PII
  ↓
[EmbeddingService] - Convert query to 384-dim vector
  ↓
[FAISSStore] - Search 4 collections:
  ├─ Tickets (historical issues)
  ├─ Code (matching source files)
  ├─ PDFs (documentation)
  └─ TestCases (related tests)
  ↓
[RetrieverService] - Collect & rank results
  ↓
[LLMProvider] (optional) - Synthesize root cause
  ↓
[OutputValidator] - Redact PII, validate schema
  ↓
Response (sanitized)
  {
    "classification": "existing|new",
    "confidence": 0.85,
    "similar_tickets": [...],
    "root_cause": "...",
    "code_recommendations": [...],
    "tests_to_run": [...],
    "tests_to_create": [...]
  }
```

---

## Usage Patterns

### Pattern 1: One-time Analysis (No Persistence)

```python
from ai.ingestion.sources import TicketIngestor
from ai.transformation.transformer import DocumentTransformer
from ai.embedding.embedder import get_embedding_service
from ai.retrieval.retriever import RetrieverService

# Load and process once
ingestor = TicketIngestor()
raw = ingestor.load("tickets.json")
transformer = DocumentTransformer()
canonical = transformer.transform_tickets(raw)

# Embed query and search
embeddings = get_embedding_service()
query_vec = embeddings.embed_single("login error")
# ... search logic ...
```

### Pattern 2: Persistent Index (Recommended)

```python
from ai.pipeline import TraceabilityPipeline

# Initialize once (creates/loads persistent vector stores)
pipeline = TraceabilityPipeline()

# Ingest data (one-time setup)
docs = pipeline.ingest_data(
    "data/tickets.json",
    "data/testcases.xlsx",
    [],
    "./backend"
)
pipeline.index_documents(docs)

# Run multiple analyses (reuses indexed vectors)
result1 = pipeline.analyze("login error")
result2 = pipeline.analyze("database timeout")
result3 = pipeline.analyze("pdf export crash")
```

### Pattern 3: Integration with FastAPI Backend

The backend FastAPI app uses this module:

```python
# In backend/app/services/langgraph_workflow.py
from ai.pipeline import TraceabilityPipeline

class TraceabilityWorkflow:
    def __init__(self):
        self.ai_pipeline = TraceabilityPipeline()
    
    async def run(self, request_text):
        # Validates input, searches, analyzes, validates output
        return await self.ai_pipeline.analyze(request_text)
```

---

## Testing

Run tests for individual layers:

```bash
# Test all layers
uv run pytest tests/ -v

# Test specific layer
uv run pytest tests/test_embeddings.py -v

# Test with coverage
uv run pytest tests/ --cov=ai --cov-report=html
```

---

## Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'langchain_text_splitters'`
**Solution**: `langchain-text-splitters` is optional. System will fallback to character-based chunking.

### Issue: `ModuleNotFoundError: No module named 'sentence_transformers'`
**Solution**: Critical dependency. Ensure `uv install` completed successfully.

### Issue: Vector store not found after ingestion
**Solution**: Check `VECTOR_STORE_PATH` directory exists. Pipeline auto-creates it.

### Issue: Slow first analysis (loading embedding model)
**Solution**: Embedding model loads on first use (~100MB). Subsequent queries are fast. Consider caching model.

---

## Architecture Diagrams

For detailed architecture diagrams showing:
- Complete pipeline flow with all layers and libraries
- Library mapping by layer  
- Guardrails input/output validation flow
- Data structure transformations
- Layer dependencies

See: **`ai/ARCHITECTURE.md`**

---

## File Structure

```
ai/
├── __init__.py
├── pipeline.py                 # Main orchestrator
├── ARCHITECTURE.md             # Detailed architecture with diagrams
│
├── ingestion/
│   ├── __init__.py
│   └── sources.py             # Data loaders (JSON, Excel, PDF, code)
│
├── transformation/
│   ├── __init__.py
│   └── transformer.py         # Canonicalize data format
│
├── chunking/
│   ├── __init__.py
│   └── chunker.py             # Split documents into chunks
│
├── embedding/
│   ├── __init__.py
│   └── embedder.py            # Text → 384-dim vectors
│
├── vectorstore/
│   ├── __init__.py
│   └── store.py               # FAISS/Chroma persistence
│
├── retrieval/
│   ├── __init__.py
│   └── retriever.py           # Multi-store search
│
├── guardrails/
│   ├── __init__.py
│   ├── validators.py          # Input/output safety
│   └── rails.yml              # Guardrails rules (optional)
│
├── reasoning/
│   ├── __init__.py
│   └── reasoner.py            # (placeholder)
│
├── workflow/
│   ├── __init__.py
│   └── orchestrator.py        # (placeholder)
│
└── research/
    ├── __init__.py
    └── research.py            # (placeholder)
```

---

## Next Steps

- [ ] Implement reasoning layer (LLM synthesis)
- [ ] Implement workflow layer (node orchestration)  
- [ ] Implement research layer (Tavily integration)
- [ ] Add batch processing utilities
- [ ] Add progress logging and metrics
- [ ] Create Docker image for pipeline
- [ ] Add API endpoint wrapper around pipeline

---

## Integration Example

Use in FastAPI backend:

```python
# backend/app/services/langgraph_workflow.py

from ai.pipeline import TraceabilityPipeline
from ai.ingestion.sources import TicketIngestor, CodeRepositoryIngestor

class TraceabilityWorkflow:
    def __init__(self):
        self.pipeline = TraceabilityPipeline()
        self.initialized = False
    
    async def initialize(self):
        if self.initialized:
            return
        
        # Load data once on startup
        docs = self.pipeline.ingest_data(
            "data/tickets.json",
            "data/testcases.xlsx",
            [],
            "./backend"
        )
        self.pipeline.index_documents(docs)
        self.initialized = True
    
    async def run(self, request_text: str):
        await self.initialize()
        return self.pipeline.analyze(request_text)
```

