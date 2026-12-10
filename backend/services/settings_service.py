"""Persistent workspace settings and governance preferences service."""
import json
from datetime import datetime, timezone
from typing import Any, Dict

from db import get_db
from utils.validators import sanitize_text, validate_positive_int

DEFAULT_WORKSPACE_SETTINGS: Dict[str, Any] = {
    "workspace_name": "Nexa Enterprise Workspace",
    "default_model": "Nexa Reasoner Pro",
    "pii_redaction_enabled": True,
    "guardrails_strict_mode": True,
    "retention_days": 90,
    "sse_notifications": True,
    "rag_top_k": 5,
    "theme": "dark",
}


def get_workspace_settings(workspace_id: str = "ws_enterprise_1") -> Dict[str, Any]:
    """Fetch persisted workspace settings merged with defaults."""
    conn = get_db()
    row = conn.execute(
        "SELECT settings_json, updated_by, updated_at FROM workspace_settings WHERE workspace_id = ?",
        (workspace_id,),
    ).fetchone()
    conn.close()

    merged = dict(DEFAULT_WORKSPACE_SETTINGS)
    meta = {"workspace_id": workspace_id, "updated_by": "system", "updated_at": None}
    if row:
        merged.update(json.loads(row["settings_json"] or "{}"))
        meta["updated_by"] = row["updated_by"]
        meta["updated_at"] = row["updated_at"]
    return {**meta, "settings": merged}


def update_workspace_settings(
    updates: Dict[str, Any],
    actor_name: str,
    workspace_id: str = "ws_enterprise_1",
) -> Dict[str, Any]:
    """Validate and persist workspace settings updates."""
    current = get_workspace_settings(workspace_id)["settings"]
    merged = dict(current)

    if "workspace_name" in updates:
        ws_name = sanitize_text(updates["workspace_name"], max_length=120)
        if ws_name:
            merged["workspace_name"] = ws_name
    if "default_model" in updates:
        merged["default_model"] = sanitize_text(updates["default_model"], max_length=80) or current["default_model"]
    if "retention_days" in updates:
        merged["retention_days"] = validate_positive_int(updates["retention_days"], "retention_days", min_value=1, max_value=3650)
    if "rag_top_k" in updates:
        merged["rag_top_k"] = validate_positive_int(updates["rag_top_k"], "rag_top_k", min_value=1, max_value=20)
    for bool_key in ("pii_redaction_enabled", "guardrails_strict_mode", "sse_notifications"):
        if bool_key in updates:
            merged[bool_key] = bool(updates[bool_key])
    if "theme" in updates and updates["theme"] in ("dark", "light"):
        merged["theme"] = updates["theme"]

    now = datetime.now(timezone.utc).isoformat()
    conn = get_db()
    conn.execute(
        """
        INSERT OR REPLACE INTO workspace_settings (workspace_id, settings_json, updated_by, updated_at)
        VALUES (?, ?, ?, ?)
        """,
        (workspace_id, json.dumps(merged), actor_name, now),
    )
    conn.execute("UPDATE workspaces SET name = ? WHERE id = ?", (merged["workspace_name"], workspace_id))
    conn.commit()
    conn.close()
    return get_workspace_settings(workspace_id)
