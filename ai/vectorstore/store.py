"""
Vector Store Layer - Persists and retrieves embeddings

Libraries:
- faiss-cpu: Fast similarity search
- chromadb: Alternative with better metadata handling

Default: FAISS (IndexFlatL2 - L2 distance)
Alternative: Chroma (with persistent client)

Interface: Abstract VectorStore with FAISS and Chroma implementations
"""
import os
import pickle
import numpy as np
from typing import List, Dict, Any, Optional, Protocol

try:
    import faiss
except ImportError:
    faiss = None

try:
    import chromadb
except ImportError:
    chromadb = None


class VectorStore(Protocol):
    """Interface for vector stores."""
    
    def add(self, vectors: np.ndarray, metadatas: List[Dict[str, Any]], ids: List[str]) -> None:
        """Add vectors with metadata."""
        ...
    
    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for similar vectors."""
        ...


class FAISSStore:
    """FAISS-based vector store (default)."""
    
    def __init__(self, dim: int, path: str):
        """Initialize FAISS store.
        
        Args:
            dim: Vector dimension (384 for all-MiniLM-L6-v2)
            path: Path to persist index
        """
        if faiss is None:
            raise RuntimeError("faiss-cpu not installed")
        
        self.dim = dim
        self.path = path
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self._metadatas: List[Dict[str, Any]] = []
        self._ids: List[str] = []
        self._index = None
        
        # Load if exists
        if os.path.exists(path + ".meta") and os.path.exists(path + ".index"):
            self._load()
        else:
            self._init_index()
    
    def _init_index(self) -> None:
        """Initialize empty FAISS index."""
        self._index = faiss.IndexFlatL2(self.dim)
    
    def _save(self) -> None:
        """Persist index and metadata."""
        data = {"metadatas": self._metadatas, "ids": self._ids}
        with open(self.path + ".meta", "wb") as f:
            pickle.dump(data, f)
        faiss.write_index(self._index, self.path + ".index")
    
    def _load(self) -> None:
        """Load index and metadata from disk."""
        with open(self.path + ".meta", "rb") as f:
            data = pickle.load(f)
            self._metadatas = data.get("metadatas", [])
            self._ids = data.get("ids", [])
        self._init_index()
        idx = faiss.read_index(self.path + ".index")
        self._index = idx
    
    def add(self, vectors: np.ndarray, metadatas: List[Dict[str, Any]], ids: List[str]) -> None:
        """Add vectors to index."""
        if self._index is None:
            self._init_index()
        
        vecs = vectors.astype(np.float32)
        if len(vecs.shape) == 1:
            vecs = vecs.reshape(1, -1)
        
        self._index.add(vecs)
        self._metadatas.extend(metadatas)
        self._ids.extend(ids)
        self._save()
    
    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for nearest neighbors."""
        if self._index is None or self._index.ntotal == 0:
            return []
        
        q = query_vector.astype(np.float32)
        if len(q.shape) == 1:
            q = q.reshape(1, -1)
        
        D, I = self._index.search(q, min(top_k, self._index.ntotal))
        
        results = []
        for dist, idx in zip(D[0], I[0]):
            if idx < 0 or idx >= len(self._metadatas):
                continue
            # L2 distance -> similarity (higher is more similar with L2 norm)
            score = 1.0 / (1.0 + float(dist))
            results.append({
                "score": score,
                "metadata": self._metadatas[idx],
                "id": self._ids[idx],
            })
        return results


class ChromaStore:
    """Chroma-based vector store (alternative)."""
    
    def __init__(self, collection_name: str = "default", persist_directory: Optional[str] = None):
        """Initialize Chroma store."""
        if chromadb is None:
            raise RuntimeError("chromadb not installed")
        
        self.client = chromadb.PersistentClient(path=persist_directory) if persist_directory else chromadb.Client()
        self.collection_name = collection_name
        
        try:
            self.collection = self.client.get_collection(name=collection_name)
        except Exception:
            self.collection = self.client.create_collection(name=collection_name)
    
    def add(self, vectors: List[List[float]], metadatas: List[Dict[str, Any]], ids: List[str]) -> None:
        """Add vectors with metadata."""
        self.collection.add(ids=ids, embeddings=vectors, metadatas=metadatas)
    
    def search(self, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for similar vectors."""
        res = self.collection.query(query_embeddings=[query_vector], n_results=top_k)
        out = []
        for idx, dist in enumerate(res.get("distances", [[]])[0]):
            meta = res.get("metadatas", [[]])[0][idx]
            score = 1.0 / (1.0 + dist)
            out.append({
                "score": score,
                "metadata": meta,
                "id": res.get("ids", [[]])[0][idx],
            })
        return out


def create_vectorstore(kind: str = "faiss", *args, **kwargs) -> VectorStore:
    """Factory to create vector store."""
    if kind == "faiss":
        return FAISSStore(*args, **kwargs)
    elif kind == "chroma":
        return ChromaStore(*args, **kwargs)
    else:
        raise ValueError(f"Unknown vector store: {kind}")
