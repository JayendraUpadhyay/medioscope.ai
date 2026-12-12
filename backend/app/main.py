"""FastAPI entrypoint for the MediScope AI MVP."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import settings
from .models import ChatRequest, ResearchRequest
from .services.analyzer import build_report
from .services.chat import answer
from .services.extractor import extract_all
from .store import store

APP_DIR = Path(__file__).resolve().parent
FRONTEND_FILE = APP_DIR.parents[1] / "frontend" / "index.html"

app = FastAPI(title="MediScope AI", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def index() -> FileResponse:
    """Serve the single-file frontend from a file-relative path."""
    return FileResponse(FRONTEND_FILE)


@app.get("/api/health")
async def health() -> dict:
    """Return a lightweight service status suitable for smoke checks."""
    return {"status": "ok", "mock_mode": settings.mock_mode}


@app.post("/api/research")
async def research(request: ResearchRequest) -> dict:
    """Research trusted sources, save the report, and return its session ID."""
    raw_findings, visited, failed = await extract_all(request.query)
    report = await build_report(request.query, raw_findings, visited, failed)
    session_id = store.save(report, raw_findings)
    return {"session_id": session_id, "report": report.model_dump(mode="json")}


@app.post("/api/chat")
async def chat(request: ChatRequest) -> dict:
    """Answer a source-grounded follow-up for an existing session."""
    return {"answer": await answer(request.session_id, request.message)}
