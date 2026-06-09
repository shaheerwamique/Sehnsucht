# AI Pipeline Architecture

## Overview

The AI Traceability Matrix system is organized into independent layers that process user requests through data ingestion, transformation, embedding, retrieval, reasoning, and output validation.

---

## 1. Complete Pipeline Flow Diagram

```mermaid
graph LR
    subgraph Input["Input Sources"]
        JSON["JSON Tickets<br/>(historical)"]
        XLSX["Excel Test Cases<br/>(spreadsheet)"]
        PDF["PDF Documents<br/>(requirements, docs)"]
        REPO["Code Repository<br/>(source files)"]
    end
    
    subgraph Ingest["Ingestion Layer"]
        TI["TicketIngestor<br/>(pypdf)"]
        TCi["TestCaseIngestor<br/>(pandas, openpyxl)"]
        PI["PDFIngestor<br/>(pypdf, pymupdf)"]
        CI["CodeRepositoryIngestor<br/>(os)"]
    end
    
    subgraph Transform["Transformation Layer"]
        DTX["DocumentTransformer<br/>(normalize,<br/>metadata)"]
    end
    
    subgraph Chunk["Chunking Layer"]
        CH["DocumentChunker<br/>(RecursiveCharacterTextSplitter,<br/>TokenTextSplitter)"]
    end
    
    subgraph Embed["Embedding Layer"]
        EM["EmbeddingService<br/>(sentence-transformers<br/>all-MiniLM-L6-v2<br/>→ 384-dim vectors)"]
    end
    
    subgraph Store["Vector Store Layer"]
        FAISS["FAISSStore<br/>(IndexFlatL2,<br/>faiss-cpu)"]
        CHROMA["ChromaStore<br/>(chromadb,<br/>optional)"]
    end
    
    subgraph Retrieve["Retrieval Layer"]
        RET["RetrieverService<br/>(multi-store search,<br/>re-ranking)"]
    end
    
    subgraph Reason["Reasoning Layer"]
        LLM["LLMProvider<br/>(OpenAI,<br/>optional stub)"]
        ROOT["Root Cause<br/>Reasoner<br/>(synthesis)"]
    end
    
    subgraph Valid["Guardrails Layer"]
        INPUT["InputValidator<br/>(injection detection,<br/>PII alert)"]
        OUTPUT["OutputValidator<br/>(schema check,<br/>PII redaction)"]
    end
    
    subgraph Response["Output"]
        RESULT["Analysis Result<br/>{<br/>  classification,<br/>  confidence,<br/>  similar_tickets,<br/>  root_cause,<br/>  code_recommendations,<br/>  tests_to_run,<br/>  tests_to_create<br/>}"]
    end
    
    JSON --> TI
    XLSX --> TCi
    PDF --> PI
    REPO --> CI
    
    TI --> DTX
    TCi --> DTX
    PI --> DTX
    CI --> DTX
    
    DTX --> CH
    CH --> EM
    EM --> FAISS
    EM --> CHROMA
    
    INPUT --> RET
    RET --> FAISS
    RET --> CHROMA
    RET --> LLM
    LLM --> ROOT
    ROOT --> OUTPUT
    OUTPUT --> RESULT
```

---

## 2. Library Mapping by Layer

### Ingestion Layer
**Input processing and data extraction**

| Data Source | Library | Usage |
|---|---|---|
| JSON tickets | `json` | Load ticket exports |
| Excel testcases | `pandas`, `openpyxl` | Read spreadsheet, parse metadata |
| PDF documents | `pypdf`, `pymupdf` (fitz) | Extract text with fallback methods |
| Source code | `os` | Recursive file traversal, language detection |

### Transformation Layer
**Normalize raw data into canonical schema**

| Operation | Library | Usage |
|---|---|---|
| Data normalization | `json`, `pandas` | Standardize fields, clean text |
| Metadata enrichment | Python builtins | Add timestamps, source tracking |
| Text encoding | Python `codecs` | UTF-8 handling, special chars |

### Chunking Layer
**Split documents into semantic overlapping chunks**

| Strategy | Library | Parameters | Use Case |
|---|---|---|---|
| Recursive splitting | `langchain-text-splitters` | chunk_size=400-800, overlap=150 | Tickets, PDFs |
| Token-based splitting | `langchain-text-splitters` | chunk_size=600-1200 tokens | Code files |
| Fallback chunking | Python string slicing | Character-based | If langchain unavailable |

### Embedding Layer
**Convert text to dense vectors**

| Component | Library | Specification | Output |
|---|---|---|---|
| Model | `sentence-transformers` | `all-MiniLM-L6-v2` | 384-dimensional float32 |
| Batch inference | `sentence-transformers` | normalize_embeddings=False | Multiple embeddings at once |
| Similarity | numpy | `np.dot()`, `np.linalg.norm()` | Cosine similarity [-1, 1] |

### Vector Store Layer
**Persist and retrieve embeddings**

| Backend | Library | Index Type | Metadata | Persistence |
|---|---|---|---|---|
| **Primary** | `faiss-cpu` | `IndexFlatL2` (L2 distance) | Pickle-based | Binary index + pickle |
| **Alternative** | `chromadb` | Distance-based (configurable) | Native metadata | SQLite + vectors |

### Retrieval Layer
**Search across multiple stores**

| Operation | Library | Input | Output |
|---|---|---|---|
| Multi-store search | Custom orchestration | Query text | {tickets, code, pdfs, testcases} |
| Re-ranking | Embedding similarity | Candidates | Sorted by cosine similarity |
| Threshold filtering | numpy | Scores | score >= 0.5 |

### Reasoning Layer
**LLM-based synthesis and analysis**

| Function | Library | Provider | Fallback |
|---|---|---|---|
| Re-ranking | `openai` | GPT-4, GPT-3.5 | Rule-based scoring |
| Root cause analysis | `openai` | GPT-4 | Heuristic combination |
| Fix recommendations | `openai` | GPT-3.5 | Template-based |
| Web research | `tavily-python` | Tavily API | Skip if unavailable |

### Guardrails Layer
**Input/output validation and safety**

| Check | Library | Patterns | Stage |
|---|---|---|---|
| Injection detection | regex (`re`) | SQL, script patterns | **Input validation** |
| PII detection | regex (`re`) | SSN, CC, API keys | **Input** + **Output** |
| Schema validation | `pydantic` v2 | JSON schema | **Output validation** |
| PII redaction | regex (`re`) | Pattern replacement | **Output** (before return) |
| Guardrails rules | `guardrails-ai` (optional) | YAML-based | Input/Output both |

---

## 3. Guardrails Flow Diagram

```mermaid
graph TD
    User["User Input"]
    
    User -->|Text| IV["INPUT VALIDATION<br/>(InputValidator)"]
    
    IV -->|Check Length| LEN{"Length >= 5?"}
    LEN -->|No| INVALID["❌ Rejected:<br/>Input too short"]
    LEN -->|Yes| MALIC["Check for<br/>Malicious Patterns"]
    
    MALIC -->|SQL, Script?| BLOCK["❌ Rejected:<br/>Injection detected"]
    MALIC -->|Safe| PII["Detect PII"]
    
    PII -->|SSN, CC, Keys found| WARN["⚠️  Warning:<br/>PII detected<br/>(proceed with caution)"]
    PII -->|No PII| PROCEED["✅ Proceed to<br/>Processing"]
    
    WARN --> PROCEED
    
    PROCEED -->|Embed, Search,<br/>Reason| ANALYSIS["PROCESSING"]
    
    ANALYSIS -->|Results| OV["OUTPUT VALIDATION<br/>(OutputValidator)"]
    
    OV -->|Check Schema| SCHEMA{"Has required<br/>fields?"}
    SCHEMA -->|No| OERR["❌ Rejected:<br/>Invalid schema"]
    SCHEMA -->|Yes| REDACT["Redact PII"]
    
    REDACT -->|Replace patterns| REDACTED["SSN → [REDACTED]<br/>CC → [REDACTED]<br/>Key → [REDACTED]"]
    
    REDACTED -->|Cleaned| RETURN["✅ Return<br/>Sanitized Result"]
    
    INVALID --> USER_ERR["Error Response"]
    BLOCK --> USER_ERR
    OERR --> USER_ERR
    RETURN --> USER_RESULT["User Result"]
```

---

## 4. Data Structure Flow Diagram

```mermaid
graph LR
    subgraph Raw["Raw Data (Ingestion Output)"]
        R1["JSON Ticket:<br/>{id, title, desc,<br/>criteria}"]
        R2["Excel Row:<br/>{id, steps,<br/>results, links}"]
        R3["PDF Page:<br/>{page_num,<br/>text}"]
        R4["Code File:<br/>{path, content,<br/>language}"]
    end
    
    subgraph Canon["Canonical (Transformation Output)"]
        C["CanonicalDoc:<br/>{<br/>  id: str,<br/>  title: str,<br/>  content: str,<br/>  source: str,<br/>  metadata: {},<br/>  ingested_at: ts<br/>}"]
    end
    
    subgraph Chunked["Chunks (Chunking Output)"]
        CH["Chunk:<br/>{<br/>  chunk_id: str,<br/>  chunk_index: int,<br/>  text: str,<br/>  original_doc_id: str,<br/>  source: str,<br/>  metadata: {}<br/>}"]
    end
    
    subgraph Embedded["Embeddings (Embedding Output)"]
        EM["(n_chunks, 384)<br/>numpy.ndarray<br/>float32<br/><br/>+ metadata<br/>+ ids"]
    end
    
    subgraph Stored["Vector Store (Persistence)"    ]
        FS["FAISS:<br/>IndexFlatL2<br/>+ .meta pickle<br/>+ .index binary<br/><br/>Chroma:<br/>SQLite<br/>+ vector data"]
    end
    
    subgraph Found["Search Results (Retrieval Output)"    ]
        RES["SearchResult:<br/>{<br/>  score: float,<br/>  metadata: {},<br/>  id: str,<br/>  text: str<br/>}"]
    end
    
    subgraph Analyzed["Analysis (Reasoning Output)"]
        AN["AnalysisResult:<br/>{<br/>  classification: str,<br/>  confidence: float,<br/>  similar_tickets: [<br/>    {id, score, text}<br/>  ],<br/>  root_cause: str,<br/>  code_files: [...],<br/>  tests_to_run: [...],<br/>  tests_to_create: [...],<br/>  remediation: str<br/>}"]
    end
    
    subgraph Final["Final Output (After Guardrails)"    ]
        OUT["SanitizedResult:<br/>{<br/>  classification: str,<br/>  confidence: float,<br/>  similar_tickets: [<br/>    {id, score}<br/>  ],<br/>  root_cause: str,<br/>  ...)<br/><br/>⚠️ PII Redacted<br/>✅ Schema Valid"]
    end
    
    R1 --> C
    R2 --> C
    R3 --> C
    R4 --> C
    
    C --> CH
    
    CH -->|"embed()<br/>(384-dim)"| EM
    
    EM --> FS
    
    FS -->|"search()<br/>(similarity)"| RES
    
    RES -->|"analyze()<br/>(LLM)"| AN
    
    AN -->|"validate()<br/>redact()"| OUT
    
    style Raw fill:#e1f5ff
    style Canon fill:#f3e5f5
    style Chunked fill:#fff3e0
    style Embedded fill:#fce4ec
    style Stored fill:#e0f2f1
    style Found fill:#f1f8e9
    style Analyzed fill:#ede7f6
    style Final fill:#c8e6c9
```

---

## 5. Configuration & Environment

```python
# Embedding Model
EMBEDDING_MODEL = "all-MiniLM-L6-v2"  # 384-dimensional
EMBEDDING_BATCH_SIZE = 32

# Vector Store
VECTOR_STORE_TYPE = "faiss"  # or "chroma"
VECTOR_STORE_PATH = "./data/vector_stores/"

# Chunking
CHUNK_SIZES = {
    "tickets": 400,
    "pdfs": 800,
    "code": 1000,
    "testcases": 400,
}
CHUNK_OVERLAPS = {
    "tickets": 150,
    "pdfs": 150,
    "code": 200,
    "testcases": 50,
}

# Retrieval
SIMILARITY_THRESHOLD = 0.5
TOP_K_RESULTS = 5

# Optional LLM
OPENAI_API_KEY = <set in .env>
OPENAI_MODEL = "gpt-4"  # or "gpt-3.5-turbo"

# Optional Research
TAVILY_API_KEY = <set in .env>

# Guardrails
GUARDRAILS_YAML = "./ai/guardrails/rails.yml"
ENABLE_PII_REDACTION = True
```

---

## 6. Layer Dependencies

```mermaid
graph TB
    INGEST["Ingestion<br/>(pypdf, pandas, os)"]
    TRANS["Transformation<br/>(json)"]
    CHUNK["Chunking<br/>(langchain-text-splitters)"]
    EMBED["Embedding<br/>(sentence-transformers)"]
    STORE["Vector Store<br/>(faiss or chromadb)"]
    RET["Retrieval<br/>(embedding+numpy)"]
    GUARD_IN["Input Guardrails<br/>(regex)"]
    REASON["Reasoning<br/>(openai,tavily)"]
    GUARD_OUT["Output Guardrails<br/>(pydantic,regex)"]
    
    GUARD_IN -->|blocks bad input| INGEST
    INGEST --> TRANS
    TRANS --> CHUNK
    CHUNK --> EMBED
    EMBED --> STORE
    STORE --> RET
    RET --> REASON
    REASON --> GUARD_OUT
    
    REASON -.->|web research| TAVILY["tavily-python"]
    REASON -.->|synthesis| LLM["openai"]
    
    style INGEST fill:#bbdefb
    style TRANS fill:#e1bee7
    style CHUNK fill:#ffe0b2
    style EMBED fill:#f8bbd0
    style STORE fill:#b2dfdb
    style RET fill:#dcedc8
    style REASON fill:#ede7f6
    style GUARD_IN fill:#ffccbc
    style GUARD_OUT fill:#ffccbc
```

---

## 7. File Organization

```
ai/
├── ingestion/
│   ├── __init__.py
│   └── sources.py           # TicketIngestor, TestCaseIngestor, PDFIngestor, CodeRepositoryIngestor
│
├── transformation/
│   ├── __init__.py
│   └── transformer.py       # DocumentTransformer (normalize to canonical schema)
│
├── chunking/
│   ├── __init__.py
│   └── chunker.py           # DocumentChunker, RecursiveChunker, TokenChunker
│
├── embedding/
│   ├── __init__.py
│   └── embedder.py          # EmbeddingService (sentence-transformers wrapper)
│
├── vectorstore/
│   ├── __init__.py
│   └── store.py             # FAISSStore, ChromaStore, create_vectorstore()
│
├── retrieval/
│   ├── __init__.py
│   └── retriever.py         # RetrieverService (multi-store search)
│
├── guardrails/
│   ├── __init__.py
│   ├── validators.py        # InputValidator, OutputValidator, GuardrailsOrchestrator
│   └── rails.yml            # YAML rules (optional guardrails-ai format)
│
├── reasoning/
│   ├── __init__.py
│   └── reasoner.py          # (Placeholder: LLMProvider, RootCauseReasoner)
│
├── workflow/
│   ├── __init__.py
│   └── orchestrator.py      # (Placeholder: Node orchestration, state machine)
│
├── research/
│   ├── __init__.py
│   └── research.py          # (Placeholder: TavilyService, web research)
│
└── pipeline.py              # Standalone runner (combine all layers)
```

---

## 8. Usage Example

```python
# Example: Load data, process, and analyze

from ai.ingestion.sources import TicketIngestor, CodeRepositoryIngestor
from ai.transformation.transformer import DocumentTransformer
from ai.chunking.chunker import DocumentChunker
from ai.embedding.embedder import get_embedding_service
from ai.vectorstore.store import create_vectorstore, FAISSStore
from ai.retrieval.retriever import RetrieverService
from ai.guardrails.validators import GuardrailsOrchestrator

# 1. Load data
ticket_ingestor = TicketIngestor()
raw_tickets = ticket_ingestor.load("data/tickets.json")

# 2. Transform to canonical format
transformer = DocumentTransformer()
canonical_docs = transformer.transform_tickets(raw_tickets)

# 3. Chunk documents
chunker = DocumentChunker()
all_chunks = []
for doc in canonical_docs:
    chunks = chunker.chunk_document(doc)
    all_chunks.extend(chunks)

# 4. Embed chunks
embeddings_svc = get_embedding_service()
texts = [c["text"] for c in all_chunks]
vectors = embeddings_svc.embed_texts(texts)

# 5. Store embeddings
store = create_vectorstore("faiss", dim=384, path="./data/tickets_store")
store.add(vectors, all_chunks, [c["chunk_id"] for c in all_chunks])

# 6. Retrieve & rank
retriever = RetrieverService({"tickets": store}, threshold=0.5)
query = "Login authentication failing for enterprise users"
results = retriever.search(query, top_k=5)
print(results["tickets"])

# 7. Apply guardrails
guardrails = GuardrailsOrchestrator()
validation = guardrails.validate_input(query)
if validation["valid"]:
    print(f"Input accepted (warnings: {validation.get('warning')})")
else:
    print(f"Input blocked: {validation['reason']}")
```

