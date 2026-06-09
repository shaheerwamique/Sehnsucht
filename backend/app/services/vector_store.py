import os
import pickle
import numpy as np
from typing import List, Dict, Any, Optional

try:
    import faiss
except Exception:
    faiss = None

try:
    import chromadb
    from chromadb.utils import embedding_functions
except Exception:
    chromadb = None


class FaissStore:
    def __init__(self, dim: int, path: str):
        self.dim = dim
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self._metadatas: List[Dict[str, Any]] = []
        self._ids: List[str] = []
        self._index = None
        if os.path.exists(path + ".meta") and os.path.exists(path + ".index"):
            self._load()
        else:
            self._init_index()

    def _init_index(self) -> None:
        if faiss is None:
            raise RuntimeError("faiss not available")
        self._index = faiss.IndexFlatL2(self.dim)

    def _save(self) -> None:
        data = {
            "metadatas": self._metadatas,
            "ids": self._ids,
        }
        with open(self.path + ".meta", "wb") as f:
            pickle.dump(data, f)
        faiss.write_index(self._index, self.path + ".index")

    def _load(self) -> None:
        with open(self.path + ".meta", "rb") as f:
            data = pickle.load(f)
            self._metadatas = data.get("metadatas", [])
            self._ids = data.get("ids", [])
        self._init_index()
        idx = faiss.read_index(self.path + ".index")
        self._index = idx

    def add(self, vectors: np.ndarray, metadatas: List[Dict[str, Any]], ids: List[str]) -> None:
        if self._index is None:
            self._init_index()
        self._index.add(vectors.astype(np.float32))
        self._metadatas.extend(metadatas)
        self._ids.extend(ids)
        self._save()

    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Dict[str, Any]]:
        if self._index is None or (hasattr(self._index, "ntotal") and self._index.ntotal == 0):
            return []
        D, I = self._index.search(np.array([query_vector]).astype(np.float32), top_k)
        results = []
        for dist, idx in zip(D[0], I[0]):
            if idx < 0 or idx >= len(self._metadatas):
                continue
            meta = self._metadatas[idx]
            results.append({"score": float(1.0 / (1.0 + float(dist))), "metadata": meta})
        return results


class ChromaStore:
    """A thin wrapper around chromadb collections. Falls back if chromadb isn't installed."""
    def __init__(self, collection_name: str = "default", persist_directory: Optional[str] = None):
        if chromadb is None:
            raise RuntimeError("chromadb is not installed")
        self.client = chromadb.PersistentClient(path=persist_directory) if persist_directory else chromadb.Client()
        self.collection_name = collection_name
        try:
            self.collection = self.client.get_collection(name=collection_name)
        except Exception:
            self.collection = self.client.create_collection(name=collection_name)

    def add(self, vectors: List[List[float]], metadatas: List[Dict[str, Any]], ids: List[str]) -> None:
        ef = embedding_functions.DefaultEmbeddingFunction()
        self.collection.add(ids=ids, embeddings=vectors, metadatas=metadatas)

    def search(self, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        res = self.collection.query(query_embeddings=[query_vector], n_results=top_k)
        out = []
        for idx, score in enumerate(res.get("distances", [[]])[0]):
            meta = res.get("metadatas", [[]])[0][idx]
            out.append({"score": float(1.0 / (1.0 + score)), "metadata": meta})
        return out


def get_store(kind: str, *args, **kwargs):
    if kind == "faiss":
        return FaissStore(*args, **kwargs)
    if kind == "chroma":
        return ChromaStore(*args, **kwargs)
    raise ValueError("unknown store kind")
