"""
Retrieval Layer - Similarity search and ranking

Responsibilities:
- Search across all vector stores (tickets, testcases, code, PDFs)
- Compute similarity scores
- Rank results by relevance
- Threshold-based filtering

Strategy:
1. Embed query using embedding service
2. Search all 4 stores (tickets, code, PDFs, testcases)
3. Collect all results with scores
4. Filter by threshold (default 0.5)
5. Rank by similarity
6. Return top-k per store
"""
from typing import List, Dict, Any
import numpy as np
from ai.embedding.embedder import get_embedding_service


class RetrieverService:
    """Retrieves and ranks relevant content from vector stores."""
    
    def __init__(self, stores: Dict[str, Any], threshold: float = 0.5):
        """Initialize retriever.
        
        Args:
            stores: Dict of {name: VectorStore} for each collection
            threshold: Minimum similarity score to include result (0-1)
        """
        self.stores = stores
        self.threshold = threshold
        self.embeddings = get_embedding_service()
    
    def search(self, query: str, top_k: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        """Search across all stores.
        
        Args:
            query: User query text
            top_k: Maximum results per store
            
        Returns:
            {
                "tickets": [result],
                "code": [result],
                "pdfs": [result],
                "testcases": [result],
            }
        """
        # Embed query once
        query_embedding = self.embeddings.embed_single(query)
        
        results = {}
        for store_name, store in self.stores.items():
            try:
                raw_results = store.search(query_embedding, top_k=top_k)
                # Filter by threshold
                filtered = [r for r in raw_results if r.get("score", 0) >= self.threshold]
                results[store_name] = filtered
            except Exception as e:
                print(f"Error searching {store_name}: {e}")
                results[store_name] = []
        
        return results
    
    def rerank(self, query: str, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Re-rank candidates using similarity scores.
        
        Args:
            query: User query
            candidates: List of candidates with 'text' or 'metadata' fields
            
        Returns:
            Sorted candidates (highest score first)
        """
        query_embedding = self.embeddings.embed_single(query)
        
        scored = []
        for cand in candidates:
            text = cand.get("text") or str(cand.get("metadata", ""))
            cand_embedding = self.embeddings.embed_single(text)
            score = self.embeddings.similarity(query_embedding, cand_embedding)
            scored.append({**cand, "rerank_score": score})
        
        return sorted(scored, key=lambda x: x.get("rerank_score", 0), reverse=True)
    
    def search_by_type(self, query: str, store_name: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search single store type.
        
        Args:
            query: Query text
            store_name: Name of store to search
            top_k: Maximum results
            
        Returns:
            List of search results
        """
        if store_name not in self.stores:
            return []
        
        store = self.stores[store_name]
        query_embedding = self.embeddings.embed_single(query)
        
        try:
            results = store.search(query_embedding, top_k=top_k)
            return [r for r in results if r.get("score", 0) >= self.threshold]
        except Exception as e:
            print(f"Error searching {store_name}: {e}")
            return []
