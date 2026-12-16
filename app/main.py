from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

load_dotenv()

from . import storage  # noqa: E402  (after load_dotenv)
from .detector.engine import analyze as run_analysis  # noqa: E402
from .schemas import AnalyzeRequest, AnalyzeResponse  # noqa: E402

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="PromptBarrier", version="0.1.0")


@app.on_event("startup")
def _startup() -> None:
    storage.init_db()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "llm_enabled": bool(os.environ.get("ANTHROPIC_API_KEY"))}


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    result = run_analysis(req.text, use_llm=req.use_llm)
    scan_id = storage.save_scan(result)
    return AnalyzeResponse(
        id=scan_id,
        verdict=result.verdict,
        final_score=result.final_score,
        rule_score=result.rule_score,
        rule_matches=result.rule_matches,
        llm_available=result.llm_available,
        llm_confidence=result.llm_confidence,
        llm_reasoning=result.llm_reasoning,
        llm_error=result.llm_error,
        categories=result.categories,
    )


@app.get("/api/history")
def history(limit: int = 50) -> list[dict]:
    return storage.recent_scans(min(limit, 200))


@app.get("/api/stats")
def stats() -> dict:
    return storage.stats()


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
