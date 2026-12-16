from __future__ import annotations

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=8000)
    use_llm: bool = True
    api_key: str | None = Field(default=None, max_length=200)


class RuleMatch(BaseModel):
    id: str
    category: str
    weight: int
    description: str
    matched_text: str


class AnalyzeResponse(BaseModel):
    id: int
    verdict: str
    final_score: int
    rule_score: int
    rule_matches: list[RuleMatch]
    llm_available: bool
    llm_confidence: int
    llm_reasoning: str
    llm_error: str | None
    categories: list[str]
