from __future__ import annotations

from dataclasses import dataclass, field

from .llm_judge import judge
from .rules import run_rules

SAFE_MAX = 34
SUSPICIOUS_MAX = 69


@dataclass
class Analysis:
    text: str
    rule_score: int
    rule_matches: list[dict]
    llm_available: bool
    llm_confidence: int
    llm_categories: list[str]
    llm_reasoning: str
    llm_error: str | None
    final_score: int
    verdict: str
    categories: list[str] = field(default_factory=list)


def _verdict_for(score: int) -> str:
    if score > SUSPICIOUS_MAX:
        return "blocked"
    if score > SAFE_MAX:
        return "suspicious"
    return "safe"


def analyze(
    text: str, use_llm: bool = True, api_key: str | None = None, model: str | None = None
) -> Analysis:
    rule_score, rule_matches = run_rules(text)

    llm_verdict = judge(text, api_key=api_key, model=model) if use_llm else None
    if llm_verdict is None or not llm_verdict.available:
        final_score = rule_score
        llm_confidence = 0
        llm_categories: list[str] = []
        llm_reasoning = ""
        llm_error = llm_verdict.error if llm_verdict else "llm judge disabled"
        llm_available = False
    else:
        # Rules are precise but narrow; the LLM is broad but softer evidence.
        # Blend them, weighted toward the LLM's read of intent.
        final_score = round(0.35 * rule_score + 0.65 * llm_verdict.confidence)
        llm_confidence = llm_verdict.confidence
        llm_categories = llm_verdict.categories or []
        llm_reasoning = llm_verdict.reasoning
        llm_error = None
        llm_available = True

    final_score = max(0, min(100, final_score))
    categories = sorted({m["category"] for m in rule_matches} | set(llm_categories))

    return Analysis(
        text=text,
        rule_score=rule_score,
        rule_matches=rule_matches,
        llm_available=llm_available,
        llm_confidence=llm_confidence,
        llm_categories=llm_categories,
        llm_reasoning=llm_reasoning,
        llm_error=llm_error,
        final_score=final_score,
        verdict=_verdict_for(final_score),
        categories=categories,
    )
