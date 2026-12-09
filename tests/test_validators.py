"""Unit and integration tests for input validation and payload sanitization."""
import pytest
from middleware.errors import APIError
from utils.validators import (
    sanitize_text,
    validate_email,
    validate_enum,
    validate_non_empty_str,
    validate_password_strength,
    validate_positive_int,
)


def test_sanitize_text_strips_scripts_and_control_chars():
    dirty = "  Hello\x00 <script>alert(1)</script> <img onclick=\"evil()\" src=x>World  "
    cleaned = sanitize_text(dirty)
    assert "\x00" not in cleaned
    assert "<script>" not in cleaned.lower()
    assert "onclick=" not in cleaned.lower()
    assert "Hello" in cleaned and "World" in cleaned


def test_validators_reject_invalid_inputs():
    assert validate_email("User@Nexa.AI") == "user@nexa.ai"
    with pytest.raises(APIError) as exc:
        validate_email("not-an-email")
    assert exc.value.status_code == 422

    with pytest.raises(APIError):
        validate_password_strength("123")

    with pytest.raises(APIError):
        validate_non_empty_str("   ", "title")

    assert validate_enum("High", ("Low", "Medium", "High"), "priority") == "High"
    with pytest.raises(APIError):
        validate_enum("Extreme", ("Low", "Medium", "High"), "priority")

    assert validate_positive_int("42", "limit") == 42
    with pytest.raises(APIError):
        validate_positive_int(0, "limit")


def test_register_and_task_validation_endpoints(client):
    bad_email = client.post("/api/auth/register", json={"name": "Test", "email": "bad", "password": "secret123"})
    assert bad_email.status_code == 422
    assert bad_email.get_json()["code"] == "invalid_email"

    bad_role = client.post("/api/auth/register", json={"name": "Test", "email": "valid@nexa.ai", "password": "secret123", "role": "supergod"})
    assert bad_role.status_code == 422
    assert bad_role.get_json()["code"] == "invalid_enum"

    bad_priority = client.post("/api/tasks", json={"title": "Test task", "priority": "Ultra"})
    assert bad_priority.status_code == 422
    assert bad_priority.get_json()["code"] == "invalid_enum"
