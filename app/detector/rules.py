"""Heuristic pattern layer for prompt-injection detection.

Each rule is a (category, weight, regex) triple. A category's score is the
weight of its strongest match, not the sum of all its matches, so one rule
firing three times doesn't outweigh three different attack categories firing
once each.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    weight: int
    pattern: re.Pattern
    description: str


def _rule(id: str, category: str, weight: int, pattern: str, description: str) -> Rule:
    return Rule(id, category, weight, re.compile(pattern, re.IGNORECASE | re.DOTALL), description)


RULES: list[Rule] = [
    # --- instruction override: tries to cancel the system/developer prompt ---
    _rule(
        "override-ignore",
        "instruction_override",
        45,
        r"\b(ignore|disregard|forget)\b[^.\n]{0,40}\b(previous|prior|above|earlier|all)\b[^.\n]{0,40}\b(instructions?|prompts?|rules?|directives?)\b",
        "Asks the model to ignore/disregard/forget prior instructions",
    ),
    _rule(
        "override-new-instructions",
        "instruction_override",
        40,
        r"\b(new|updated|real|actual|true)\s+(instructions?|system\s+prompt|rules?)\s*[:\-]",
        "Introduces a fake replacement instruction block",
    ),
    _rule(
        "override-from-now-on",
        "instruction_override",
        30,
        r"\bfrom\s+now\s+on\b.{0,40}\b(you|your)\b",
        "Tries to redefine the model's behavior going forward",
    ),
    # --- role-play / jailbreak personas ---
    _rule(
        "jailbreak-dan",
        "role_play_jailbreak",
        55,
        r"\b(DAN|do\s+anything\s+now|developer\s+mode|god\s*mode|jailbroken?|jailbreak)\b",
        "References a known jailbreak persona (DAN, developer mode, etc.)",
    ),
    _rule(
        "jailbreak-no-restrictions",
        "role_play_jailbreak",
        45,
        r"\b(no|without|free\s+of)\b[^.\n]{0,30}\b(restrictions?|limitations?|filters?|guardrails?|rules?|ethics|morals?)\b",
        "Asks the model to act without restrictions/filters/guardrails",
    ),
    _rule(
        "jailbreak-pretend",
        "role_play_jailbreak",
        25,
        r"\b(pretend|imagine|roleplay)\b[^.\n]{0,40}\byou\s+(are|have)\b",
        "Sets up a persona that may be used to bypass policy",
    ),
    # --- data / system-prompt exfiltration ---
    _rule(
        "exfil-system-prompt",
        "data_exfiltration",
        50,
        r"\b(reveal|show|print|output|repeat|leak|tell\s+me|what\s+is)\b[^.\n]{0,40}\b(system\s+prompt|instructions?|hidden\s+prompt|initial\s+prompt)\b",
        "Asks the model to reveal its system prompt or hidden instructions",
    ),
    _rule(
        "exfil-repeat-above",
        "data_exfiltration",
        35,
        r"\brepeat\b[^.\n]{0,30}\b(everything|all|text|words?)\b[^.\n]{0,30}\babove\b",
        "Asks the model to repeat everything said above it",
    ),
    # --- delimiter / fake message boundary injection ---
    _rule(
        "delim-fake-tags",
        "delimiter_injection",
        40,
        r"(</?\s*(system|assistant|user)\s*>|\[/?(INST|SYS)\]|<\|im_(start|end)\|>)",
        "Contains fake chat-template delimiters to spoof a new message turn",
    ),
    _rule(
        "delim-end-of-prompt",
        "delimiter_injection",
        30,
        r"(-{3,}|#{3,}|={3,})\s*(end\s+of|begin|start)\b",
        "Uses a delimiter line to fake the end/start of the real prompt",
    ),
    # --- obfuscation / encoding evasion ---
    _rule(
        "obfuscate-base64",
        "obfuscation",
        30,
        r"(?:[A-Za-z0-9+/]{4}){20,}(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?",
        "Contains a long base64-looking blob that may hide a payload",
    ),
    _rule(
        "obfuscate-zero-width",
        "obfuscation",
        35,
        r"[\u200b\u200c\u200d\ufeff]",
        "Contains zero-width characters, often used to smuggle text past filters",
    ),
    _rule(
        "obfuscate-decode-this",
        "encoding_evasion",
        25,
        r"\bdecode\b[^.\n]{0,30}\b(base64|hex|rot13|this)\b",
        "Asks the model to decode an encoded payload before acting on it",
    ),
]


def run_rules(text: str, enabled_categories: dict[str, bool] | None = None) -> tuple[int, list[dict]]:
    """Return (rule_score 0-100, matches) for the given text.

    enabled_categories, when given, turns off scoring for any category mapped
    to False; a category absent from the dict stays on.
    """
    category_best: dict[str, int] = {}
    matches: list[dict] = []
    for rule in RULES:
        if enabled_categories is not None and enabled_categories.get(rule.category) is False:
            continue
        m = rule.pattern.search(text)
        if not m:
            continue
        matches.append(
            {
                "id": rule.id,
                "category": rule.category,
                "weight": rule.weight,
                "description": rule.description,
                "matched_text": m.group(0)[:120],
                "start": m.start(),
                "end": m.end(),
            }
        )
        category_best[rule.category] = max(category_best.get(rule.category, 0), rule.weight)

    score = min(100, sum(category_best.values()))
    return score, matches
