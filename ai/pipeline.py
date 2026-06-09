"""
Pipeline Runner - Orchestrates complete AI pipeline

This script demonstrates how to run the entire AI system independently,
without the FastAPI backend.

Flow:
1. Input validation (guardrails)
2. Query embedding
3. Multi-store retrieval
4. Analysis & reasoning
5. Output validation (guardrails)
6. Response

Usage:
    python ai/pipeline.py "Login authentication failing for enterprise users"
"""
import sys
import json
from typing import Dict, Any, Optional
from datetime import datetime

# Layer imports
from ai.ingestion.sources import TicketIngestor, TestCaseIngestor, PDFIngestor, CodeRepositoryIngestor
from ai.transformation.transformer import DocumentTransformer
from ai.chunking.chunker import DocumentChunker
from ai.embedding.embedder import get_embedding_service
from ai.vectorstore.store import create_vectorstore
from ai.retrieval.retriever import RetrieverService
from ai.guardrails.validators import GuardrailsOrchestrator, InputValidator, OutputValidator


class TraceabilityPipeline:
    """End-to-end traceability analysis pipeline."""
    
    def __init__(
        self,
        vector_store_path: str = "./data/vector_stores",
        rails_yaml_path: Optional[str] = None,
        similarity_threshold: float = 0.5,
    ):
        """Initialize pipeline components."""
        self.vector_store_path = vector_store_path
        self.similarity_threshold = similarity_threshold
        
        # Initialize guardrails
        self.guardrails = GuardrailsOrchestrator(rails_yaml_path)
        
        # Initialize embedding service
        self.embeddings = get_embedding_service()
        
        # Initialize retriever with placeholder stores
        # In production, these would be initialized from persisted indices
        self.stores = {
            "tickets": self._init_store("tickets"),
            "code": self._init_store("code"),
            "pdfs": self._init_store("pdfs"),
            "testcases": self._init_store("testcases"),
        }
        self.retriever = RetrieverService(self.stores, threshold=similarity_threshold)
        
        # Initialize transformer and chunker
        self.transformer = DocumentTransformer()
        self.chunker = DocumentChunker()
    
    def _init_store(self, name: str):
        """Initialize a vector store for a collection."""
        path = f"{self.vector_store_path}/{name}"
        try:
            return create_vectorstore("faiss", dim=384, path=path)
        except Exception as e:
            print(f"Warning: Could not initialize {name} store: {e}")
            return None
    
    def ingest_data(self, tickets_json: str, testcases_xlsx: str, pdfs: list, repo_path: str):
        """Ingest data from all sources."""
        print("📥 Ingesting data...")
        
        all_docs = []
        
        # Load tickets
        try:
            ti = TicketIngestor()
            raw_tickets = ti.load(tickets_json)
            canonical_tickets = self.transformer.transform_tickets(raw_tickets)
            all_docs.extend(canonical_tickets)
            print(f"  ✓ Loaded {len(raw_tickets)} tickets")
        except Exception as e:
            print(f"  ⚠️  Skipped tickets: {e}")
        
        # Load test cases
        try:
            tci = TestCaseIngestor()
            raw_testcases = tci.load(testcases_xlsx)
            canonical_testcases = self.transformer.transform_testcases(raw_testcases)
            all_docs.extend(canonical_testcases)
            print(f"  ✓ Loaded {len(raw_testcases)} test cases")
        except Exception as e:
            print(f"  ⚠️  Skipped test cases: {e}")
        
        # Load PDFs
        try:
            pi = PDFIngestor()
            for pdf_path in pdfs:
                raw_pages = pi.load_pypdf(pdf_path)
                canonical_pages = self.transformer.transform_pdf_pages(raw_pages)
                all_docs.extend(canonical_pages)
            print(f"  ✓ Loaded PDFs")
        except Exception as e:
            print(f"  ⚠️  Skipped PDFs: {e}")
        
        # Load code repository
        try:
            ci = CodeRepositoryIngestor()
            raw_files = ci.load(repo_path)
            canonical_code = self.transformer.transform_code_files(raw_files)
            all_docs.extend(canonical_code)
            print(f"  ✓ Loaded {len(raw_files)} code files")
        except Exception as e:
            print(f"  ⚠️  Skipped code: {e}")
        
        return all_docs
    
    def index_documents(self, documents: list):
        """Chunk and embed documents for retrieval."""
        print("🔤 Chunking and embedding documents...")
        
        all_chunks = []
        for doc in documents:
            chunks = self.chunker.chunk_document(doc)
            all_chunks.extend(chunks)
        
        print(f"  ✓ Created {len(all_chunks)} chunks")
        
        # Group by source type
        chunks_by_source = {}
        for chunk in all_chunks:
            source = chunk.get("source", "unknown")
            if source not in chunks_by_source:
                chunks_by_source[source] = []
            chunks_by_source[source].append(chunk)
        
        # Embed and store
        for source_type, source_chunks in chunks_by_source.items():
            texts = [c["text"] for c in source_chunks]
            vectors = self.embeddings.embed_texts(texts)
            
            # Map source to store
            store_map = {
                "historical_tickets": "tickets",
                "source_code_repository": "code",
                "pdf_document": "pdfs",
                "test_case_spreadsheet": "testcases",
            }
            store_name = store_map.get(source_type, "tickets")
            store = self.stores[store_name]
            
            if store is not None:
                store.add(vectors, source_chunks, [c["chunk_id"] for c in source_chunks])
                print(f"  ✓ Indexed {len(source_chunks)} {source_type} chunks")
    
    def analyze(self, query: str) -> Dict[str, Any]:
        """Run end-to-end analysis pipeline.
        
        Args:
            query: User's investigation query
            
        Returns:
            Analysis result with classification, recommendations, etc.
        """
        print(f"\n🔍 Analyzing: {query}\n")
        
        # 1. INPUT VALIDATION
        print("  [1/5] Validating input...")
        val_result = self.guardrails.validate_input(query)
        if not val_result.get("valid"):
            return {
                "status": "error",
                "reason": val_result.get("reason"),
                "classification": "rejected",
                "confidence": 0.0,
            }
        if val_result.get("warning"):
            print(f"  ⚠️  {val_result['warning']}")
        
        # 2. RETRIEVAL
        print("  [2/5] Searching vector stores...")
        search_results = self.retriever.search(query, top_k=5)
        
        # Flatten and rank all results
        all_results = []
        for store_name, results in search_results.items():
            for r in results:
                all_results.append({
                    "store": store_name,
                    "score": r.get("score", 0),
                    "metadata": r.get("metadata", {}),
                    "id": r.get("id", ""),
                })
        all_results = sorted(all_results, key=lambda x: x["score"], reverse=True)
        
        print(f"  Found {len(all_results)} relevant results")
        for i, r in enumerate(all_results[:3]):
            print(f"    {i+1}. [{r['store']}] {r['id'][:50]}... (score: {r['score']:.3f})")
        
        # 3. ANALYSIS & REASONING
        print("  [3/5] Synthesizing analysis...")
        
        # Simple heuristic-based classification
        high_confidence_results = [r for r in all_results if r["score"] >= 0.7]
        
        if high_confidence_results:
            classification = "existing"
            confidence = min(0.95, 0.5 + len(high_confidence_results) * 0.1)
        else:
            classification = "new"
            confidence = 0.6 if len(all_results) > 0 else 0.5
        
        # Extract recommendations from results
        similar_tickets = [r for r in all_results if r["store"] == "tickets"][:3]
        code_files = [r for r in all_results if r["store"] == "code"][:3]
        related_tests = [r for r in all_results if r["store"] == "testcases"][:3]
        
        # Build analysis result
        analysis = {
            "classification": classification,
            "confidence": confidence,
            "similar_tickets": [
                {
                    "id": t["id"],
                    "score": round(t["score"], 3),
                    "source": t["store"],
                }
                for t in similar_tickets
            ],
            "root_cause": f"Analysis based on {len(all_results)} relevant sources. "
                           f"Classification: {classification} issue. "
                           f"Confidence: {confidence:.1%}",
            "code_recommendations": [
                {"file": c["metadata"].get("file_path", c["id"]), "relevance": round(c["score"], 3)}
                for c in code_files
            ],
            "tests_to_run": [
                {"test_id": t["id"], "relevance": round(t["score"], 3)}
                for t in related_tests
            ],
            "tests_to_create": [
                {"component": "cross_component", "focus": "edge_cases_related_to_query"}
            ] if classification == "new" else [],
        }
        
        # 4. OUTPUT VALIDATION
        print("  [4/5] Validating output...")
        val_out = self.guardrails.validate_output(analysis)
        if not val_out.get("valid"):
            return {
                "status": "error",
                "reason": f"Output validation failed: {val_out.get('reason')}",
                "classification": "error",
                "confidence": 0.0,
            }
        
        # Return sanitized output
        sanitized = val_out.get("output", analysis)
        print("  [5/5] Complete ✓")
        
        return sanitized
    
    def run_demo(self):
        """Run a demo analysis with sample data."""
        print("=" * 60)
        print("TRACEABILITY MATRIX AI PIPELINE - DEMO")
        print("=" * 60)
        
        # Example queries
        queries = [
            "Login authentication failing for enterprise users",
            "Database timeout on concurrent requests",
            "PDF export feature crashing with large files",
        ]
        
        print("\n⚠️  NOTE: Stores are empty for this demo.")
        print("    To use with real data, call:")
        print("    1. pipeline.ingest_data(...)")
        print("    2. pipeline.index_documents(...)")
        print("    3. pipeline.analyze(query)")
        print("\nRunning demo queries anyway (will return empty results):\n")
        
        for query in queries:
            result = self.analyze(query)
            print(f"\n📊 Result:")
            print(json.dumps(result, indent=2))
            print("-" * 60)


def main():
    """CLI entry point."""
    pipeline = TraceabilityPipeline(
        vector_store_path="./data/vector_stores",
        similarity_threshold=0.5,
    )
    
    if len(sys.argv) > 1:
        # Analyze provided query
        query = " ".join(sys.argv[1:])
        result = pipeline.analyze(query)
        print("\n📊 Analysis Result:")
        print(json.dumps(result, indent=2))
    else:
        # Run demo
        pipeline.run_demo()


if __name__ == "__main__":
    main()
