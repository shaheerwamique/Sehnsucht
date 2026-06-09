"""
Embedding Layer - Converts text to dense vector embeddings

Library: sentence-transformers (all-MiniLM-L6-v2 by default)

Model: all-MiniLM-L6-v2
- Dimension: 384
- Fast inference
- Good for semantic similarity
- Multilingual support (partially)
"""
from typing import List
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None


class EmbeddingService:
    """Converts text to embedding vectors."""
    
    EMBEDDING_DIM = 384  # all-MiniLM-L6-v2 dimension
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """Initialize embedding model.
        
        Args:
            model_name: HuggingFace model identifier
        """
        if SentenceTransformer is None:
            raise RuntimeError("sentence-transformers not installed")
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Embed multiple texts.
        
        Args:
            texts: List of text strings
            
        Returns:
            (n_texts, 384) numpy array of float32 embeddings
        """
        if not texts:
            return np.array([], dtype=np.float32).reshape(0, self.EMBEDDING_DIM)
        
        embeddings = self.model.encode(
            texts,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=False,
        )
        return embeddings.astype(np.float32)
    
    def embed_single(self, text: str) -> np.ndarray:
        """Embed a single text.
        
        Args:
            text: Single text string
            
        Returns:
            (384,) numpy array
        """
        return self.embed_texts([text])[0]
    
    def similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Compute cosine similarity between two embeddings.
        
        Args:
            vec1: (384,) embedding
            vec2: (384,) embedding
            
        Returns:
            Similarity score in [-1, 1]
        """
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(np.dot(vec1, vec2) / (norm1 * norm2))


# Global singleton for reuse
_embedding_service = None


def get_embedding_service(model_name: str = "all-MiniLM-L6-v2") -> EmbeddingService:
    """Get global embedding service (lazy initialization)."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService(model_name)
    return _embedding_service
