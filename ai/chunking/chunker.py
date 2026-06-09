"""
Chunking & Splitting Layer - Breaks documents into semantic chunks

Libraries:
- langchain-text-splitters: RecursiveCharacterTextSplitter (primary)
- TokenTextSplitter for code
- Fallback to simple char-based splitting if not available

Chunking strategies:
- Tickets: 400 chars, 150 overlap
- PDFs: 800 chars, 150 overlap
- Code: 600-1200 chars (token-based)
- Test cases: per-step splitting with 400 chars, 50 overlap
"""
from typing import List, Dict, Any

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter, TokenTextSplitter
except Exception:
    RecursiveCharacterTextSplitter = None
    TokenTextSplitter = None


class ChunkingStrategy:
    """Base class for chunking strategies."""
    
    def chunk(self, text: str) -> List[str]:
        """Split text into chunks."""
        raise NotImplementedError


class RecursiveChunker(ChunkingStrategy):
    """Uses RecursiveCharacterTextSplitter from langchain."""
    
    def __init__(self, chunk_size: int, overlap: int):
        self.chunk_size = chunk_size
        self.overlap = overlap
        if RecursiveCharacterTextSplitter:
            self.splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=overlap,
                separators=["\n\n", "\n", " ", ""],
            )
        else:
            self.splitter = None
    
    def chunk(self, text: str) -> List[str]:
        if self.splitter:
            return self.splitter.split_text(text)
        return self._fallback_chunk(text)
    
    def _fallback_chunk(self, text: str) -> List[str]:
        """Simple char-based fallback."""
        chunks = []
        start = 0
        n = len(text)
        while start < n:
            end = min(start + self.chunk_size, n)
            chunks.append(text[start:end])
            start += self.chunk_size - self.overlap
        return chunks


class TokenChunker(ChunkingStrategy):
    """Uses TokenTextSplitter for code (token-aware splitting)."""
    
    def __init__(self, chunk_size: int, overlap: int):
        self.chunk_size = chunk_size
        self.overlap = overlap
        if TokenTextSplitter:
            self.splitter = TokenTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=overlap,
            )
        else:
            self.splitter = None
    
    def chunk(self, text: str) -> List[str]:
        if self.splitter:
            return self.splitter.split_text(text)
        return self._fallback_chunk(text)
    
    def _fallback_chunk(self, text: str) -> List[str]:
        """Simple char-based fallback."""
        chunks = []
        start = 0
        n = len(text)
        while start < n:
            size = max(600, min(1200, n - start))
            chunks.append(text[start:start + size])
            start += size - self.overlap
        return chunks


class DocumentChunker:
    """Chunks canonical documents into overlapping semantic pieces."""
    
    def __init__(self):
        # Strategy for different document types
        self.ticket_chunker = RecursiveChunker(chunk_size=400, overlap=150)
        self.pdf_chunker = RecursiveChunker(chunk_size=800, overlap=150)
        self.code_chunker = TokenChunker(chunk_size=1000, overlap=200)
        self.testcase_chunker = RecursiveChunker(chunk_size=400, overlap=50)
    
    def chunk_document(self, doc: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Chunk a canonical document into chunks with metadata.
        
        Args:
            doc: Canonical document with 'source' field indicating type
            
        Returns:
            List of chunks with original metadata preserved
        """
        source = doc.get("source", "unknown")
        
        # Select chunker based on document type
        if source == "historical_tickets":
            chunker = self.ticket_chunker
        elif source == "pdf_document":
            chunker = self.pdf_chunker
        elif source == "source_code_repository":
            chunker = self.code_chunker
        elif source == "test_case_spreadsheet":
            chunker = self.testcase_chunker
        else:
            chunker = self.ticket_chunker  # default
        
        # Split content
        content = str(doc.get("content", ""))
        if not content or len(content.strip()) < 10:
            # Too short to chunk; return as single chunk
            return [{
                "chunk_id": f"{doc.get('id')}_chunk_0",
                "chunk_index": 0,
                "text": content,
                "original_doc_id": doc.get("id"),
                "source": source,
                "metadata": doc.get("metadata", {}),
            }]
        
        chunks = chunker.chunk(content)
        out = []
        for idx, chunk_text in enumerate(chunks):
            out.append({
                "chunk_id": f"{doc.get('id')}_chunk_{idx}",
                "chunk_index": idx,
                "text": chunk_text,
                "original_doc_id": doc.get("id"),
                "source": source,
                "metadata": doc.get("metadata", {}),
            })
        return out
