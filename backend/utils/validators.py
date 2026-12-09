"""Input validation schemas and payload sanitization helpers for NexaAI."""
import re
from typing import Iterable, Optional

from middleware.errors import APIError

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
SCRIPT_TAG_RE = re.compile(r"<\s*/?\s*script[^>]*>", re.IGNORECASE)
EVENT_HANDLER_RE = re.compile(r"\bon\w+\s*=\s*(['\"]).*?\1", re.IGNORECASE)
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(value: Optional[str], max_length: int = 4000, strip_dangerous: bool = True) -> str:
    """Normalize whitespace, remove control characters, and strip unsafe script patterns."""
    if value is None:
        return ""
    text = str(value)
    text = CONTROL_CHARS_RE.sub("", text).strip()
    if strip_dangerous:
        text = SCRIPT_TAG_RE.sub("", text)
        text = EVENT_HANDLER_RE.sub("", text)
    if max_length > 0 and len(text) > max_length:
        text = text[:max_length]
    return text


def validate_email(email: Optional[str]) -> str:
    """Validate and normalize an email address."""
    cleaned = sanitize_text(email, max_length=254).lower()
    if not cleaned or not EMAIL_RE.match(cleaned):
        raise APIError("Valid email address is required", status_code=422, code="invalid_email", details={"field": "email"})
    return cleaned


def validate_password_strength(password: Optional[str], min_length: int = 6) -> str:
    """Validate minimum password length and reject empty/whitespace passwords."""
    pwd = str(password or "").strip()
    if len(pwd) < min_length:
        raise APIError(
            f"Password must be at least {min_length} characters",
            status_code=422,
            code="weak_password",
            details={"field": "password", "min_length": min_length},
        )
    if len(pwd) > 128:
        raise APIError("Password exceeds maximum length of 128 characters", status_code=422, code="invalid_password")
    return pwd


def validate_non_empty_str(value: Optional[str], field: str, max_length: int = 500) -> str:
    """Ensure a string field is non-empty after sanitization."""
    cleaned = sanitize_text(value, max_length=max_length)
    if not cleaned:
        raise APIError(f"Field '{field}' is required", status_code=422, code="missing_field", details={"field": field})
    return cleaned


def validate_enum(value: Optional[str], allowed: Iterable[str], field: str, default: Optional[str] = None) -> str:
    """Validate a value belongs to an allowed set of options."""
    allowed_list = list(allowed)
    if (value is None or str(value).strip() == "") and default is not None:
        return default
    cleaned = sanitize_text(value, max_length=100)
    if cleaned not in allowed_list:
        raise APIError(
            f"Invalid '{field}' value. Allowed: {', '.join(allowed_list)}",
            status_code=422,
            code="invalid_enum",
            details={"field": field, "allowed": allowed_list},
        )
    return cleaned


def validate_positive_int(value, field: str, min_value: int = 1, max_value: int = 1_000_000) -> int:
    """Validate an integer falls within [min_value, max_value]."""
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise APIError(f"Field '{field}' must be an integer", status_code=422, code="invalid_integer", details={"field": field})
    if parsed < min_value or parsed > max_value:
        raise APIError(
            f"Field '{field}' must be between {min_value} and {max_value}",
            status_code=422,
            code="out_of_range",
            details={"field": field, "min": min_value, "max": max_value},
        )
    return parsed
