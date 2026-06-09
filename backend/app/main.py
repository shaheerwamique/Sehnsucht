from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.routes import router as api_router
from .core.logging import setup_logging
from .core.config import settings

app = FastAPI(title="Traceability Matrix Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

setup_logging()

app.include_router(api_router, prefix="/api")

@app.get("/health")
async def health():
    return {"status": "ok", "mode": settings.mode}
