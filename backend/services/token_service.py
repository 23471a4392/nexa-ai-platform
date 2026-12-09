"""HMAC-signed expiring session token service backed by SQLite."""
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from config import config
from db import get_db


def _sign_session_id(session_id: str, nonce: str) -> str:
    payload = f"{session_id}.{nonce}".encode("utf-8")
    secret = config.SECRET_KEY.encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def issue_session_token(
    user_id: str,
    ttl_seconds: int = 86400,
    ip_address: str = "",
    user_agent: str = "",
) -> Dict[str, str]:
    """Create, persist, and sign a new expiring session token for a user."""
    session_id = f"sess_{uuid.uuid4().hex[:12]}"
    nonce = secrets.token_hex(16)
    sig = _sign_session_id(session_id, nonce)
    raw_token = f"{session_id}.{nonce}.{sig}"
    token_hash = _hash_token(raw_token)

    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(seconds=max(1, ttl_seconds))).isoformat()
    created_at = now.isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO user_sessions (id, user_id, token_hash, expires_at, revoked, ip_address, user_agent, created_at)
        VALUES (?, ?, ?, ?, 0, ?, ?, ?)
        """,
        (session_id, user_id, token_hash, expires_at, ip_address[:64], user_agent[:256], created_at),
    )
    conn.commit()
    conn.close()

    return {
        "token": raw_token,
        "session_id": session_id,
        "expires_at": expires_at,
    }


def validate_session_token(token: str) -> Optional[str]:
    """Verify token HMAC signature, expiry, and revocation status. Returns user_id or None."""
    if not token or token.count(".") != 2:
        return None
    session_id, nonce, sig = token.split(".", 2)
    expected_sig = _sign_session_id(session_id, nonce)
    if not hmac.compare_digest(sig, expected_sig):
        return None

    token_hash = _hash_token(token)
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT user_id, expires_at, revoked FROM user_sessions WHERE id = ? AND token_hash = ?",
        (session_id, token_hash),
    )
    row = cur.fetchone()
    conn.close()

    if not row or row["revoked"]:
        return None
    try:
        exp = datetime.fromisoformat(row["expires_at"])
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp <= datetime.now(timezone.utc):
            return None
    except ValueError:
        return None
    return row["user_id"]


def revoke_session_token(token: str) -> bool:
    """Revoke a specific session token in SQLite."""
    if not token:
        return False
    token_hash = _hash_token(token)
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE user_sessions SET revoked = 1 WHERE token_hash = ?", (token_hash,))
    changed = cur.rowcount > 0
    conn.commit()
    conn.close()
    return changed


def revoke_all_user_sessions(user_id: str) -> int:
    """Revoke all active sessions belonging to the given user."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ? AND revoked = 0", (user_id,))
    count = cur.rowcount
    conn.commit()
    conn.close()
    return count


def list_user_sessions(user_id: str) -> List[Dict[str, str]]:
    """List active, non-expired sessions for a user without exposing token hashes."""
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, user_id, expires_at, ip_address, user_agent, created_at
        FROM user_sessions
        WHERE user_id = ? AND revoked = 0 AND expires_at > ?
        ORDER BY created_at DESC
        """,
        (user_id, now_iso),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows
