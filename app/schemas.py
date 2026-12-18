from __future__ import annotations

from pydantic import BaseModel, Field

from .detector.engine import DEFAULT_BLOCKED_THRESHOLD, DEFAULT_SUSPICIOUS_THRESHOLD


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=8000)
    use_llm: bool = True
    api_key: str | None = Field(default=None, max_length=200)
    enabled_categories: dict[str, bool] | None = None
    suspicious_threshold: int = Field(default=DEFAULT_SUSPICIOUS_THRESHOLD, ge=1, le=99)
    blocked_threshold: int = Field(default=DEFAULT_BLOCKED_THRESHOLD, ge=1, le=100)


class RuleMatch(BaseModel):
    id: str
    category: str
    weight: int
    description: str
    matched_text: str
    start: int
    end: int


class AnalyzeResponse(BaseModel):
    verdict: str
    final_score: int
    rule_score: int
    rule_matches: list[RuleMatch]
    llm_available: bool
    llm_confidence: int
    llm_reasoning: str
    llm_error: str | None
    categories: list[str]


class ChatMessage(BaseModel):
    role: str
    content: str = Field(max_length=6000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)
    api_key: str | None = Field(default=None, max_length=200)


class ChatResponse(BaseModel):
    available: bool
    reply: str = ""
    error: str | None = None
