"""API key hashing, verification, expiration, and scope enforcement service."""
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Dict, Optional

from flask import g, jsonify, request
from db import get_db

SCOPE_CAPABILITIES = {
    "Full Access": {"read", "write", "index", "admin", "inference"},
    "Read & Index Only": {"read", "index"},
    "Inference Only": {"read", "inference"},
    "Read Only": {"read"},
}


def hash_api_key(raw_key: str) -> str:
    """Return SHA-256 hex digest of a raw API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_api_key(env: str = "Production") -> Dict[str, str]:
    """Generate a new prefixed API key, masked display prefix, and SHA-256 hash."""
    prefix_str = "nx_live_" if env == "Production" else "nx_test_"
    raw_hex = secrets.token_hex(20)
    full_key = f"{prefix_str}{raw_hex}"
    masked = f"{prefix_str}••••••••{full_key[-4:]}"
    return {
        "full_key": full_key,
        "masked_prefix": masked,
        "key_hash": hash_api_key(full_key),
    }


def scope_allows(scope: str, required_capability: Optional[str]) -> bool:
    """Return True if the key scope permits the requested capability."""
    if not required_capability:
        return True
    caps = SCOPE_CAPABILITIES.get(scope, {"read"})
    return required_capability in caps


def verify_api_key(raw_key: str, required_capability: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Verify an API key by hash (with legacy fallback), expiry, revocation, and scope."""
    if not raw_key:
        return None
    key_hash = hash_api_key(raw_key)
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM api_keys WHERE key_hash = ? OR key_value = ?",
        (key_hash, raw_key),
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        return None

    record = dict(row)
    if record.get("revoked"):
        conn.close()
        return None

    expires_at = record.get("expires_at")
    if expires_at:
        try:
            exp = datetime.fromisoformat(expires_at)
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= datetime.now(timezone.utc):
                conn.close()
                return None
        except ValueError:
            pass

    if not scope_allows(record.get("scope", "Full Access"), required_capability):
        conn.close()
        return None

    now = datetime.now(timezone.utc).isoformat()
    cur.execute("UPDATE api_keys SET last_used = ? WHERE id = ?", (now, record["id"]))
    conn.commit()
    conn.close()
    record["last_used"] = now
    return record


def create_api_key_record(
    user_id: str,
    name: str,
    env: str = "Production",
    scope: str = "Full Access",
    expires_in_days: Optional[int] = None,
) -> Dict[str, Any]:
    """Create and persist a hashed API key record in SQLite."""
    generated = generate_api_key(env)
    key_id = f"key_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(days=int(expires_in_days))).isoformat() if expires_in_days else None

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO api_keys (id, workspace_id, user_id, name, key_value, key_hash, prefix, env, scope, expires_at, revoked, last_used, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'Just now', ?)
        """,
        (
            key_id,
            "ws_enterprise_1",
            user_id,
            name,
            generated["masked_prefix"],
            generated["key_hash"],
            generated["masked_prefix"],
            env,
            scope,
            expires_at,
            now.isoformat(),
        ),
    )
    conn.commit()
    conn.close()

    return {
        "id": key_id,
        "name": name,
        "key": generated["full_key"],
        "prefix": generated["masked_prefix"],
        "env": env,
        "scope": scope,
        "expires_at": expires_at,
    }


def require_api_key(required_capability: Optional[str] = None):
    """Flask route decorator enforcing X-API-Key authentication and scope."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            raw_key = request.headers.get("X-API-Key", "").strip()
            record = verify_api_key(raw_key, required_capability=required_capability)
            if not record:
                return jsonify({"error": "Invalid, expired, or insufficient-scope API key"}), 401
            g.api_key_record = record
            return fn(*args, **kwargs)
        return wrapper
    return decorator
