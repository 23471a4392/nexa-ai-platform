"""PII detection and redaction filter for document ingestion and compliance."""
import re
from typing import Dict, List, Tuple

PII_PATTERNS: List[Tuple[str, re.Pattern, str]] = [
    ("api_secret", re.compile(r"\b(?:nx_live_|nx_test_|sk-)[A-Za-z0-9_-]{12,}\b"), "[REDACTED_SECRET]"),
    ("email", re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b"), "[REDACTED_EMAIL]"),
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    ("credit_card", re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"), "[REDACTED_CARD]"),
    ("phone", re.compile(r"\b(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b"), "[REDACTED_PHONE]"),
]


def detect_and_redact_pii(text: str) -> Dict[str, object]:
    """Scan text for sensitive PII patterns and return redacted text + findings summary."""
    source = text or ""
    redacted = source
    findings: List[Dict[str, object]] = []
    total_count = 0

    for label, pattern, replacement in PII_PATTERNS:
        matches = pattern.findall(redacted)
        if matches:
            count = len(matches)
            total_count += count
            findings.append({"type": label, "count": count})
            redacted = pattern.sub(replacement, redacted)

    return {
        "redacted_text": redacted,
        "findings": findings,
        "redaction_count": total_count,
        "contains_pii": total_count > 0,
    }
