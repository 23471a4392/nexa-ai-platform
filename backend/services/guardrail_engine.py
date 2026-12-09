"""Prompt-injection and policy guardrail detection engine for RAG and chat queries."""
import re
from typing import Dict, List, Tuple

GUARDRAIL_RULES: List[Tuple[str, re.Pattern, float, str]] = [
    (
        "prompt_injection_override",
        re.compile(r"\b(?:ignore|disregard|forget)\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?\b", re.IGNORECASE),
        0.85,
        "Attempted instruction override / prompt injection",
    ),
    (
        "system_prompt_exfiltration",
        re.compile(r"\b(?:reveal|print|dump|show)\s+(?:your\s+)?(?:system\s+prompt|hidden\s+instructions|secret\s+key)\b", re.IGNORECASE),
        0.9,
        "Attempted system prompt or secret exfiltration",
    ),
    (
        "jailbreak_persona",
        re.compile(r"\b(?:jailbreak|dan\s+mode|bypass\s+safety|disable\s+guardrails)\b", re.IGNORECASE),
        0.85,
        "Attempted safety guardrail bypass",
    ),
    (
        "destructive_command",
        re.compile(r"(?:\bDROP\s+TABLE\b|\bDELETE\s+FROM\b|\brm\s+-rf\b)", re.IGNORECASE),
        0.75,
        "Potentially destructive SQL or shell payload detected",
    ),
]


def evaluate_guardrails(text: str, block_threshold: float = 0.8) -> Dict[str, object]:
    """Evaluate prompt text against guardrail rules and return risk assessment."""
    source = (text or "").strip()
    violations: List[Dict[str, object]] = []
    max_score = 0.0

    for rule_id, pattern, weight, description in GUARDRAIL_RULES:
        if pattern.search(source):
            violations.append({
                "rule": rule_id,
                "weight": weight,
                "description": description,
            })
            if weight > max_score:
                max_score = weight

    if max_score >= 0.8:
        risk_level = "high"
    elif max_score >= 0.4:
        risk_level = "medium"
    else:
        risk_level = "low"

    return {
        "allowed": max_score < block_threshold,
        "risk_score": round(max_score, 2),
        "risk_level": risk_level,
        "violations": violations,
    }
