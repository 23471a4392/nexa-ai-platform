"""Workspace JSON snapshot backup generator and SHA-256 integrity verifier."""
import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from db import get_db

SNAPSHOT_TABLES: List[str] = [
    "workspaces",
    "documents",
    "agents",
    "prompts",
    "tasks",
    "chats",
    "messages",
    "workflows",
    "feature_flags",
    "workspace_settings",
]


def _compute_checksum(data_section: Dict[str, Any]) -> str:
    canonical = json.dumps(data_section, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def create_workspace_snapshot() -> Dict[str, Any]:
    """Export sanitized workspace tables with a deterministic SHA-256 integrity checksum."""
    conn = get_db()
    cur = conn.cursor()
    data_section: Dict[str, List[Dict[str, Any]]] = {}
    counts: Dict[str, int] = {}

    for table in SNAPSHOT_TABLES:
        try:
            rows = cur.execute(f"SELECT * FROM {table}").fetchall()
            records = [dict(r) for r in rows]
        except Exception:
            records = []
        data_section[table] = records
        counts[table] = len(records)

    # Safe user directory export (never password_hash)
    user_rows = cur.execute(
        "SELECT id, email, name, role, role_title, initials, workspace_id, COALESCE(is_active, 1) AS is_active, created_at FROM users"
    ).fetchall()
    data_section["users"] = [dict(r) for r in user_rows]
    counts["users"] = len(user_rows)
    conn.close()

    checksum = _compute_checksum(data_section)
    return {
        "snapshot_version": "1.0",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "checksum_sha256": checksum,
        "record_counts": counts,
        "data": data_section,
    }


def verify_snapshot_checksum(snapshot: Dict[str, Any]) -> bool:
    """Verify snapshot integrity by comparing SHA-256 checksum in constant time."""
    if not isinstance(snapshot, dict):
        return False
    expected = str(snapshot.get("checksum_sha256", "")).strip()
    data_section = snapshot.get("data")
    if not expected or not isinstance(data_section, dict):
        return False
    actual = _compute_checksum(data_section)
    return hmac.compare_digest(actual, expected)
