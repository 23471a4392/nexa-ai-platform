"""Unit and integration tests for HMAC-signed session tokens and persistent session store."""
from app import SESSIONS
from services.token_service import (
    issue_session_token,
    validate_session_token,
    revoke_session_token,
)


def test_issue_and_validate_hmac_token():
    issued = issue_session_token("u_admin", ttl_seconds=3600, ip_address="127.0.0.1")
    token = issued["token"]
    assert token.count(".") == 2
    assert validate_session_token(token) == "u_admin"

    # Tampering signature fails validation
    parts = token.split(".")
    tampered = f"{parts[0]}.{parts[1]}.{'0' * len(parts[2])}"
    assert validate_session_token(tampered) is None


def test_expired_token_is_rejected():
    issued = issue_session_token("u_admin", ttl_seconds=1)
    # Force expiration in DB
    from db import get_db
    conn = get_db()
    conn.execute("UPDATE user_sessions SET expires_at = '2020-01-01T00:00:00+00:00' WHERE id = ?", (issued["session_id"],))
    conn.commit()
    conn.close()
    assert validate_session_token(issued["token"]) is None


def test_session_persists_across_memory_clear_and_revokes_on_logout(client):
    res = client.post("/api/auth/login", json={"email": "engineer@nexa.ai", "password": "engineer123"})
    assert res.status_code == 200
    token = res.get_json()["token"]
    assert "expires_at" in res.get_json()

    # Clear in-memory map to verify DB persistence
    SESSIONS.clear()
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.get_json()["user"]["email"] == "engineer@nexa.ai"

    # Check sessions list endpoint
    sess_res = client.get("/api/auth/sessions", headers={"Authorization": f"Bearer {token}"})
    assert sess_res.status_code == 200
    assert len(sess_res.get_json()["sessions"]) >= 1

    # Logout revokes token
    out = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert out.status_code == 200
    me_after = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401


def test_revoke_all_sessions_endpoint(client):
    res = client.post("/api/auth/login", json={"email": "member@nexa.ai", "password": "member123"})
    token = res.get_json()["token"]
    rev = client.post("/api/auth/revoke-all", headers={"Authorization": f"Bearer {token}"})
    assert rev.status_code == 200
    assert rev.get_json()["revoked_count"] >= 1
    assert validate_session_token(token) is None
