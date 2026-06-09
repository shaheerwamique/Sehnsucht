import os
import numpy as np
from typing import List
from ..services.embeddings import get_embeddings
from ..services.vector_store import FaissStore
from ..utils.excel_ingest import read_testcases_excel
from ..utils.pdf_ingest import extract_text_pymupdf, chunk_text_blocks
from ..utils.code_ingest import read_repository_files, chunk_code


class IngestionService:
    def __init__(self, store_dir: str = "./vector_store"):
        self.store_dir = store_dir
        os.makedirs(store_dir, exist_ok=True)
        self.embedding = get_embeddings()

    async def ingest_tickets(self, json_path: str) -> None:
        import json
        with open(json_path, "r", encoding="utf-8") as f:
            tickets = json.load(f)
        texts = []
        metadatas = []
        ids = []
        for t in tickets:
            text = "\n".join([t.get("title", ""), t.get("description", ""), t.get("acceptance_criteria", "")])
            texts.append(text)
            metadatas.append({"ticket_id": t.get("id"), "title": t.get("title"), "description": t.get("description")})
            ids.append(str(t.get("id")))
        vecs = np.array(self.embedding.embed(texts)).astype(np.float32)
        store = FaissStore(vecs.shape[1], os.path.join(self.store_dir, "tickets"))
        store.add(vecs, metadatas, ids)

    async def ingest_testcases(self, excel_path: str) -> None:
        tests = read_testcases_excel(excel_path)
        texts = [t["name"] + "\n" + str(t.get("steps", "")) for t in tests]
        metadatas = tests
        ids = [t.get("test_case_id", str(i)) for i, t in enumerate(tests)]
        vecs = np.array(self.embedding.embed(texts)).astype(np.float32)
        store = FaissStore(vecs.shape[1], os.path.join(self.store_dir, "testcases"))
        store.add(vecs, metadatas, ids)

    async def ingest_pdfs(self, pdf_path: str) -> None:
        pages = extract_text_pymupdf(pdf_path)
        chunks = chunk_text_blocks(pages, chunk_size=800, overlap=150)
        texts = [c["text"] for c in chunks]
        metadatas = chunks
        ids = [f"pdf-{i}" for i in range(len(chunks))]
        vecs = np.array(self.embedding.embed(texts)).astype(np.float32)
        store = FaissStore(vecs.shape[1], os.path.join(self.store_dir, "pdfs"))
        store.add(vecs, metadatas, ids)

    async def ingest_repository(self, repo_path: str) -> None:
        files = read_repository_files(repo_path)
        texts = []
        metadatas = []
        ids = []
        for f in files:
            chunks = chunk_code(f["text"])
            for c in chunks:
                texts.append(c["text"])
                meta = {"repo": f["repo"], "path": f["path"], "chunk_index": c["chunk_index"], "snippet": c["text"][:400]}
                metadatas.append(meta)
                ids.append(f"{f['path']}-{c['chunk_index']}")
        if not texts:
            return
        vecs = np.array(self.embedding.embed(texts)).astype(np.float32)
        store = FaissStore(vecs.shape[1], os.path.join(self.store_dir, "code"))
        store.add(vecs, metadatas, ids)
