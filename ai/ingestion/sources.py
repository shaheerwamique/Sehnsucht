"""
Ingestion Layer - Reads data from various sources

Library: pypdf, pymupdf, pandas, openpyxl, os
"""
import json
import os
from typing import List, Dict, Any
import pandas as pd
from pypdf import PdfReader
import fitz


class TicketIngestor:
    """Ingest historical tickets from JSON export."""
    
    def load(self, path: str) -> List[Dict[str, Any]]:
        """Load tickets from JSON file.
        
        Args:
            path: Path to JSON file with tickets
            
        Returns:
            List of ticket dicts with id, title, description, acceptance_criteria
        """
        with open(path, "r", encoding="utf-8") as f:
            tickets = json.load(f)
        return tickets


class TestCaseIngestor:
    """Ingest test cases from Excel spreadsheet."""
    
    def load(self, path: str, sheet_name: str | None = None) -> List[Dict[str, Any]]:
        """Load test cases from Excel.
        
        Args:
            path: Path to Excel file
            sheet_name: Optional sheet name
            
        Returns:
            List of test case dicts
        """
        df = pd.read_excel(path, sheet_name=sheet_name, engine="openpyxl")
        out = []
        for _, row in df.fillna("").iterrows():
            out.append({
                "test_case_id": str(row.get("test_case_id") or row.get("id") or ""),
                "name": row.get("name", ""),
                "component": row.get("component", ""),
                "steps": row.get("steps", ""),
                "expected_results": row.get("expected_results", ""),
                "linked_ticket_ids": row.get("linked_ticket_ids", ""),
            })
        return out


class PDFIngestor:
    """Ingest PDF documents using pypdf and pymupdf."""
    
    def load_pypdf(self, path: str) -> List[Dict[str, Any]]:
        """Extract text from PDF using pypdf."""
        reader = PdfReader(path)
        docs = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            docs.append({"page": i + 1, "text": text, "source": path, "method": "pypdf"})
        return docs
    
    def load_pymupdf(self, path: str) -> List[Dict[str, Any]]:
        """Extract text from PDF using pymupdf (fitz)."""
        docs = []
        doc = fitz.open(path)
        for i in range(len(doc)):
            page = doc[i]
            text = page.get_text()
            docs.append({"page": i + 1, "text": text, "source": path, "method": "pymupdf"})
        return docs


class CodeRepositoryIngestor:
    """Ingest source code files from repository."""
    
    TEXT_EXTS = {".py", ".js", ".ts", ".tsx", ".vue"}
    
    def load(self, repo_path: str) -> List[Dict[str, Any]]:
        """Recursively load code files from repository."""
        out = []
        for root, _, files in os.walk(repo_path):
            for f in files:
                _, ext = os.path.splitext(f)
                if ext.lower() in self.TEXT_EXTS:
                    path = os.path.join(root, f)
                    try:
                        with open(path, "r", encoding="utf-8") as fh:
                            text = fh.read()
                    except Exception:
                        continue
                    out.append({
                        "repo": os.path.basename(repo_path),
                        "path": os.path.relpath(path, repo_path),
                        "text": text,
                        "language": self._detect_language(ext),
                    })
        return out
    
    def _detect_language(self, ext: str) -> str:
        """Detect programming language from file extension."""
        lang_map = {".py": "python", ".js": "javascript", ".ts": "typescript", ".tsx": "typescript", ".vue": "vue"}
        return lang_map.get(ext.lower(), "unknown")
