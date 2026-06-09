import os
from typing import List, Dict

TEXT_EXTS = {".py", ".js", ".ts", ".tsx", ".vue"}

try:
    from langchain_text_splitters import TokenTextSplitter
except Exception:
    TokenTextSplitter = None


def read_repository_files(repo_path: str) -> List[Dict]:
    out = []
    for root, _, files in os.walk(repo_path):
        for f in files:
            _, ext = os.path.splitext(f)
            if ext.lower() in TEXT_EXTS:
                path = os.path.join(root, f)
                try:
                    with open(path, "r", encoding="utf-8") as fh:
                        text = fh.read()
                except Exception:
                    continue
                out.append({"repo": os.path.basename(repo_path), "path": os.path.relpath(path, repo_path), "text": text})
    return out


def chunk_code(text: str, min_size: int = 600, max_size: int = 1200, overlap: int = 200):
    # Prefer a token-based splitter for code when available
    if TokenTextSplitter is not None:
        splitter = TokenTextSplitter(chunk_size=max_size, chunk_overlap=overlap)
        pieces = splitter.split_text(text)
        return [{"chunk_index": i, "text": p} for i, p in enumerate(pieces)]
    # fallback to simple char-based splitting
    n = len(text)
    start = 0
    idx = 0
    chunks = []
    while start < n:
        size = max(min_size, min(max_size, n - start))
        chunk = text[start:start + size]
        chunks.append({"chunk_index": idx, "text": chunk})
        start += size - overlap
        idx += 1
    return chunks
