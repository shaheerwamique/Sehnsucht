# Traceability Matrix Agent — Node.js/TypeScript Alternative Stack

This document outlines equivalent packages and architecture for building the same Traceability Matrix Agent in Node.js with TypeScript.

## Python → Node.js Package Equivalents

| Python Package | Node.js/TypeScript Equivalent | Purpose | Notes |
|---|---|---|---|
| `pypdf` | `pdfjs-dist` or `pdf-parse` | PDF text extraction | `pdf-parse` is simpler; `pdfjs-dist` more powerful |
| `pymupdf` (fitz) | `pdfjs-dist` with `canvas` | Advanced PDF parsing & metadata | Use with `node-canvas` for page rendering |
| `faiss-cpu` | `faiss-node` or `ml.js` | Vector store (FAISS) | `faiss-node` is direct port; `ml.js` is pure JS alternative |
| `chromadb` | `chroma-client` (official) | Vector store (Chroma) | TypeScript types available via `@chroma-ai/chroma-sdk` |
| `sentence-transformers` | `@xenova/transformers` (ONNX) or `openai` embeddings | Text embeddings | `@xenova/transformers` runs locally (ONNX Runtime); OpenAI is managed |
| `all-MiniLM-L6-v2` | `@xenova/transformers` with model cache | Embedding model | Auto-downloads first use; use locally without API calls |
| `tavily-python` | `tavily-node-sdk` or REST API | Web research | Direct SDK available |
| `guardrails-ai` | `naeural-guardrails` or custom middleware | Input/output validation | Fewer mature options; consider custom implementation or JSON Schema validation |
| `fastapi` | `Express.js` + TypeScript or `Fastify` or `NestJS` | Web framework | Fastify is performant; NestJS is opinionated/scalable |
| `uvicorn` | `node` runtime or PM2 | Server | Native Node.js; use `node --loader ts-node/esm` for TypeScript |
| `pydantic v2` | `Zod` or `io-ts` or `class-validator` | Schema validation | `Zod` is popular and TypeScript-native; `class-validator` mirrors Pydantic |
| `langgraph` | `LangChain.js` graph components or custom state machine | Workflow orchestration | LangChain.js has less structured graph support; consider state machine library |
| `langchain-text-splitters` | `langchain/text_splitters` or `js-tiktoken` | Text chunking | LangChain.js includes splitters; use `js-tiktoken` for token counting |
| `python-dotenv` | `dotenv` | Environment variables | `dotenv` is standard for Node |
| `pandas` | `danfo.js` or `apache-arrow` | Data frames | `danfo.js` mimics pandas; `apache-arrow` for columnar data |
| `openpyxl` | `exceljs` or `xlsx` (SheetJS) | Excel parsing | `exceljs` is modern; `xlsx` is battle-tested |
| `numpy` | `numjs` or `apache-arrow` | Numerical arrays | `numjs` provides NumPy-like API; Arrow for columnar analytics |
| `pytest` | `jest` or `vitest` | Unit testing | `jest` is mature; `vitest` is modern/fast for TypeScript |
| `FastAPI async` | Express/Fastify with async/await | Async HTTP | Node is async by default |

## Recommended Node.js/TypeScript Tech Stack

```json
{
  "dependencies": {
    "express": "^4.18.0",
    "typescript": "^5.0.0",
    "zod": "^3.22.0",
    "axios": "^1.4.0",
    "dotenv": "^16.3.0",
    "pdfjs-dist": "^3.11.0",
    "pdf-parse": "^1.1.1",
    "@xenova/transformers": "^2.6.0",
    "chroma-client": "^1.3.0",
    "faiss-node": "^0.7.0",
    "tavily-node-sdk": "^1.0.0",
    "langchain": "^0.1.0",
    "@langchain/core": "^0.1.0",
    "@langchain/textsplitters": "^0.0.0",
    "exceljs": "^4.3.0",
    "danfo-js-node": "^1.1.0",
    "numjs": "^0.16.0",
    "joi": "^17.10.0",
    "morgan": "^1.10.0",
    "winston": "^3.10.0",
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "axios": "^1.4.0"
  },
  "devDependencies": {
    "@types/node": "^20.0.0",
    "@types/express": "^4.17.0",
    "@types/jest": "^29.0.0",
    "jest": "^29.0.0",
    "ts-jest": "^29.0.0",
    "ts-node": "^10.9.0"
  }
}
```

## Architecture Comparison

### Python Structure
```
backend/
  app/
    main.py (FastAPI app)
    api/routes.py
    core/config.py
    services/
      embeddings.py
      vector_store.py
      langgraph_workflow.py
      guardrails_service.py
      tavily_service.py
      ingestion.py
    utils/
      pdf_ingest.py
      excel_ingest.py
      code_ingest.py
```

### Node.js/TypeScript Equivalent
```
backend/
  src/
    main.ts (Express app)
    routes/
      index.ts
    config/
      index.ts
      settings.ts
    services/
      embeddings.service.ts
      vectorStore.service.ts
      workflow.service.ts
      guardrails.service.ts
      tavily.service.ts
      ingestion.service.ts
    utils/
      pdfIngest.ts
      excelIngest.ts
      codeIngest.ts
    middleware/
      errorHandler.ts
      logger.ts
  dist/ (compiled JS)
```

## Key Implementation Differences

### 1. Web Framework: Express vs FastAPI

**Python (FastAPI):**
```python
from fastapi import FastAPI
app = FastAPI()

@app.post("/api/analyze")
async def analyze(req: AnalyzeRequest) -> AnalysisResponse:
    ...
```

**Node.js (Express with TypeScript):**
```typescript
import express, { Router, Request, Response } from "express";
const router = Router();

router.post("/api/analyze", async (req: Request, res: Response) => {
  try {
    const result = await workflow.run(req.body.request_text);
    res.json(result);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});
```

### 2. Schema Validation: Pydantic → Zod

**Python:**
```python
from pydantic import BaseModel

class AnalyzeRequest(BaseModel):
    request_id: str
    request_text: str
```

**TypeScript:**
```typescript
import { z } from "zod";

const AnalyzeRequestSchema = z.object({
  request_id: z.string(),
  request_text: z.string(),
});

type AnalyzeRequest = z.infer<typeof AnalyzeRequestSchema>;
```

### 3. Embeddings: sentence-transformers → @xenova/transformers

**Python:**
```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
embeddings = model.encode(texts)
```

**TypeScript:**
```typescript
import { pipeline } from "@xenova/transformers";

const extractor = await pipeline("feature-extraction", "Xenova/all-MiniLM-L6-v2");
const embeddings = await extractor(texts);
```

### 4. PDF Extraction: pypdf/pymupdf → pdf-parse/pdfjs-dist

**Python:**
```python
from pypdf import PdfReader
import fitz

reader = PdfReader("file.pdf")
for page in reader.pages:
    text = page.extract_text()
```

**TypeScript:**
```typescript
import pdfParse from "pdf-parse";
import fs from "fs";

const pdf = await pdfParse(fs.readFileSync("file.pdf"));
for (const page of pdf.text.split("\n")) {
  // process page
}
```

### 5. Vector Store: FAISS → faiss-node or chroma-client

**Python:**
```python
import faiss
import numpy as np

index = faiss.IndexFlatL2(dimension)
index.add(vectors.astype(np.float32))
D, I = index.search(query, k)
```

**TypeScript:**
```typescript
import { Faiss } from "faiss-node";

const index = await Faiss.IndexFlatL2(dimension);
await index.add(vectors);
const [distances, indices] = await index.search(query, k);
```

### 6. Excel Parsing: openpyxl/pandas → exceljs

**Python:**
```python
import pandas as pd

df = pd.read_excel("testcases.xlsx")
for _, row in df.iterrows():
    print(row["test_case_id"])
```

**TypeScript:**
```typescript
import { Workbook } from "exceljs";

const wb = new Workbook();
await wb.xlsx.readFile("testcases.xlsx");
const ws = wb.getWorksheet(1);
ws.eachRow((row) => {
  console.log(row.getCell(1).value);
});
```

### 7. Configuration: pydantic-settings → dotenv + plain objects

**Python:**
```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    embedding_model: str = "all-MiniLM-L6-v2"
    class Config:
        env_file = ".env"
```

**TypeScript:**
```typescript
import dotenv from "dotenv";

dotenv.config();

interface Settings {
  embeddingModel: string;
  ticketSimilarityThreshold: number;
}

const settings: Settings = {
  embeddingModel: process.env.EMBEDDING_MODEL || "Xenova/all-MiniLM-L6-v2",
  ticketSimilarityThreshold: parseFloat(process.env.TICKET_SIMILARITY_THRESHOLD || "0.8"),
};
```

### 8. Workflow: LangGraph → LangChain.js + State Machine

**Python:**
```python
# LangGraph workflow with nodes
class TraceabilityWorkflow:
    async def run(self, request_text: str):
        # Node 1: Classifier
        qvec = self.embedding.embed([request_text])[0]
        # Node 2A: Re-ranker
        # ...
```

**TypeScript:**
```typescript
// Manual state machine / LangChain graph
class TraceabilityWorkflow {
  async run(requestText: string): Promise<AnalysisResponse> {
    // Node 1: Classifier
    const qvec = await this.embeddings.embed([requestText]);
    // Node 2A: Re-ranker
    // ...
  }
}
```

### 9. Testing: pytest → jest

**Python:**
```python
import pytest

def test_embeddings():
    service = EmbeddingsService()
    result = service.embed(["hello"])
    assert len(result) > 0
```

**TypeScript/Jest:**
```typescript
describe("EmbeddingsService", () => {
  it("should embed text", async () => {
    const service = new EmbeddingsService();
    const result = await service.embed(["hello"]);
    expect(result.length).toBeGreaterThan(0);
  });
});
```

## Build & Run Commands

### Python
```bash
uv install
uv run
```

### Node.js/TypeScript
```bash
npm install
npx tsc
npm start

# Or with ts-node (skip compilation)
npm install --save-dev ts-node
npx ts-node src/main.ts
```

## Performance Considerations

- **Python**: FAISS is highly optimized for vector similarity search.
- **Node.js**: `faiss-node` is a native binding; `@xenova/transformers` runs models via ONNX Runtime (slower than PyTorch on first load, then cached).
- **Recommendation**: For production similarity search, use FAISS (Python) or `faiss-node` (Node.js). For embeddings, consider a managed service (OpenAI API) in Node.js for simplicity.

## Guardrails Alternative: Custom Middleware

Since no mature Guardrails.ai equivalent exists in Node, implement custom middleware:

```typescript
// guardrails.middleware.ts
export async function validateInput(text: string): Promise<{ ok: boolean; reason?: string }> {
  const maliciousPatterns = [/DROP\s+TABLE/i, /DELETE\s+FROM/i, /<script>/i];
  for (const pattern of maliciousPatterns) {
    if (pattern.test(text)) {
      return { ok: false, reason: "Malicious pattern detected" };
    }
  }
  if (text.length < 5) {
    return { ok: false, reason: "Input too short" };
  }
  return { ok: true };
}
```

## Migration Path

To migrate from Python to Node.js:
1. Rewrite FastAPI routes → Express/Fastify endpoints.
2. Replace Pydantic models → Zod schemas.
3. Migrate embeddings → `@xenova/transformers` or external API.
4. Use `chroma-client` or `faiss-node` for vector stores (same API).
5. Rewrite ingestion utils using `pdf-parse`, `exceljs`, etc.
6. Convert LangGraph workflow → manual async state machine or LangChain.js.
7. Rewrite tests with Jest.
8. Update CI/CD for Node (npm/pnpm instead of UV).

## Summary Table

| Concern | Python | Node.js |
|---------|--------|---------|
| **Performance** | Excellent (PyTorch) | Good (ONNX Runtime for models) |
| **Async** | Native support | Native support |
| **Ecosystem** | ML-heavy, mature | Web-heavy, growing ML |
| **Deployment** | Docker, standalone binary | Docker, serverless-friendly |
| **Learning Curve** | ML folks prefer Python | Web devs prefer Node |
| **Type Safety** | Pydantic + runtime checks | TypeScript + compile-time checks |
