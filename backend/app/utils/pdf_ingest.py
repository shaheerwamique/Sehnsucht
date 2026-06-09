from typing import List, Dict
from pypdf import PdfReader
import fitz

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except Exception:
    RecursiveCharacterTextSplitter = None


def extract_text_pypdf(path: str) -> List[Dict]:
    reader = PdfReader(path)
    docs = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        docs.append({"page": i + 1, "text": text, "source": path})
    return docs


def extract_text_pymupdf(path: str) -> List[Dict]:
    docs = []
    doc = fitz.open(path)
    for i in range(len(doc)):
        page = doc[i]
        text = page.get_text()
        docs.append({"page": i + 1, "text": text, "source": path})
    return docs


def chunk_text_blocks(blocks: List[Dict], chunk_size: int = 800, overlap: int = 150) -> List[Dict]:
    out = []
    splitter = None
    if RecursiveCharacterTextSplitter is not None:
        splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=overlap)
    for b in blocks:
        text = b.get("text", "")
        if splitter:
            pieces = splitter.split_text(text)
        else:
            # fallback simple splitter
            pieces = []
            start = 0
            n = len(text)
            while start < n:
                pieces.append(text[start:start + chunk_size])
                start += chunk_size - overlap
        for idx, piece in enumerate(pieces):
            out.append({"text": piece, "page": b.get("page"), "source": b.get("source"), "chunk_index": idx})
    return out
