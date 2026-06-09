"""
Transformation Layer - Normalizes raw ingested data

Responsibilities:
- Clean and standardize data
- Add metadata (source, timestamp, provenance)
- Normalize text encodings
- Map data to canonical schemas
"""
from typing import List, Dict, Any
from datetime import datetime


class DocumentTransformer:
    """Transform raw ingested documents into canonical format."""
    
    def transform_tickets(self, raw_tickets: List[Dict]) -> List[Dict[str, Any]]:
        """Normalize tickets into canonical schema.
        
        Canonical schema:
        - id: unique identifier
        - title: ticket title
        - description: full description
        - content: combined text for chunking
        - acceptance_criteria: requirements
        - source: "json_export"
        - ingested_at: timestamp
        - metadata: additional fields
        """
        out = []
        for t in raw_tickets:
            doc = {
                "id": str(t.get("id", "")),
                "title": str(t.get("title", "")),
                "description": str(t.get("description", "")),
                "content": "\n".join([
                    str(t.get("title", "")),
                    str(t.get("description", "")),
                    str(t.get("acceptance_criteria", "")),
                ]),
                "acceptance_criteria": str(t.get("acceptance_criteria", "")),
                "source": "historical_tickets",
                "ingested_at": datetime.utcnow().isoformat(),
                "metadata": {
                    "created_at": t.get("created_at"),
                    "status": t.get("status", "open"),
                },
            }
            out.append(doc)
        return out
    
    def transform_testcases(self, raw_testcases: List[Dict]) -> List[Dict[str, Any]]:
        """Normalize test cases into canonical schema."""
        out = []
        for tc in raw_testcases:
            doc = {
                "id": str(tc.get("test_case_id", "")),
                "name": str(tc.get("name", "")),
                "component": str(tc.get("component", "")),
                "content": "\n".join([
                    str(tc.get("name", "")),
                    str(tc.get("steps", "")),
                    str(tc.get("expected_results", "")),
                ]),
                "steps": str(tc.get("steps", "")),
                "expected_results": str(tc.get("expected_results", "")),
                "source": "test_case_spreadsheet",
                "ingested_at": datetime.utcnow().isoformat(),
                "metadata": {
                    "linked_ticket_ids": tc.get("linked_ticket_ids", ""),
                    "component": tc.get("component", ""),
                },
            }
            out.append(doc)
        return out
    
    def transform_pdf_pages(self, raw_pages: List[Dict]) -> List[Dict[str, Any]]:
        """Normalize PDF pages into canonical schema."""
        out = []
        for p in raw_pages:
            doc = {
                "id": f"{p.get('source')}_page_{p.get('page')}",
                "title": f"Page {p.get('page')}",
                "content": str(p.get("text", "")),
                "source": "pdf_document",
                "ingested_at": datetime.utcnow().isoformat(),
                "metadata": {
                    "page_number": p.get("page"),
                    "document": p.get("source"),
                    "extraction_method": p.get("method", "unknown"),
                },
            }
            out.append(doc)
        return out
    
    def transform_code_files(self, raw_files: List[Dict]) -> List[Dict[str, Any]]:
        """Normalize code files into canonical schema."""
        out = []
        for f in raw_files:
            doc = {
                "id": f"{f.get('repo')}:{f.get('path')}",
                "title": f.get("path", ""),
                "content": str(f.get("text", "")),
                "source": "source_code_repository",
                "ingested_at": datetime.utcnow().isoformat(),
                "metadata": {
                    "repository": f.get("repo"),
                    "file_path": f.get("path"),
                    "language": f.get("language", "unknown"),
                },
            }
            out.append(doc)
        return out
