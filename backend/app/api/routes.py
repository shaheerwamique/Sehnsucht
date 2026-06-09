from fastapi import APIRouter, Depends, HTTPException
from ..models.schemas import (
    AnalyzeRequest,
    AnalysisResponse,
    UploadTicketsRequest,
    UploadTestcasesRequest,
    UploadPDFRequest,
    UploadRepoRequest,
)
from ..services.ingestion import IngestionService
from ..services.langgraph_workflow import TraceabilityWorkflow
from ..services.guardrails_service import GuardrailsService
from ..core.config import settings

router = APIRouter()

ingestion_svc = IngestionService()
workflow = TraceabilityWorkflow()
guard = GuardrailsService()


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(req: AnalyzeRequest):
    valid = guard.validate_input(req.request_text)
    if not valid["ok"]:
        raise HTTPException(status_code=400, detail={"status":"blocked","reason":valid["reason"]})

    result = await workflow.run(req.request_text)
    validated = guard.validate_output(result)
    if not validated["ok"]:
        raise HTTPException(status_code=500, detail={"status":"blocked","reason":validated["reason"]})
    # If guardrails returned a sanitized output, use it
    if isinstance(validated, dict) and validated.get("output"):
        return validated.get("output")
    return result


@router.post("/upload/tickets")
async def upload_tickets(req: UploadTicketsRequest):
    await ingestion_svc.ingest_tickets(req.source_path)
    return {"status": "ok"}


@router.post("/upload/testcases")
async def upload_testcases(req: UploadTestcasesRequest):
    await ingestion_svc.ingest_testcases(req.source_path)
    return {"status": "ok"}


@router.post("/upload/pdf")
async def upload_pdf(req: UploadPDFRequest):
    await ingestion_svc.ingest_pdfs(req.source_path)
    return {"status": "ok"}


@router.post("/upload/repository")
async def upload_repo(req: UploadRepoRequest):
    await ingestion_svc.ingest_repository(req.repo_path)
    return {"status": "ok"}


@router.get("/status")
async def status():
    return {"ok": True, "mode": settings.mode}
