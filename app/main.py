from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

load_dotenv()

from .chat import chat_reply  # noqa: E402  (after load_dotenv)
from .detector.engine import analyze as run_analysis  # noqa: E402
from .schemas import AnalyzeRequest, AnalyzeResponse, ChatRequest, ChatResponse  # noqa: E402

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="PromptBarrier", version="0.2.0")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "llm_mode": "bring_your_own_key",
        "server_key_configured": bool(os.environ.get("ANTHROPIC_API_KEY")),
    }


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    # req.api_key is used only for this one call, inside run_analysis, and is
    # never logged or returned, so it never touches disk.
    result = run_analysis(
        req.text,
        use_llm=req.use_llm,
        api_key=req.api_key,
        enabled_categories=req.enabled_categories,
        suspicious_threshold=req.suspicious_threshold,
        blocked_threshold=req.blocked_threshold,
    )
    return AnalyzeResponse(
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


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    # req.api_key is used only for this one call below, and is never logged.
    messages = [{"role": m.role, "content": m.content} for m in req.messages]
    result = chat_reply(messages, api_key=req.api_key)
    return ChatResponse(available=result.available, reply=result.reply, error=result.error)


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
