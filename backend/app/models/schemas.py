from pydantic import BaseModel, Field
from typing import List, Optional, Any


class AnalyzeRequest(BaseModel):
    request_id: str
    request_text: str


class UploadTicketsRequest(BaseModel):
    source_path: str


class UploadTestcasesRequest(BaseModel):
    source_path: str


class UploadPDFRequest(BaseModel):
    source_path: str


class UploadRepoRequest(BaseModel):
    repo_path: str


class AnalysisResponse(BaseModel):
    classification: str
    confidence: float
    similar_tickets: List[Any] = []
    root_cause: Optional[str] = None
    solution_summary: Optional[str] = None
    code_recommendations: List[Any] = []
    tests_to_run: List[Any] = []
    tests_to_create: List[Any] = []
    references: List[str] = []
