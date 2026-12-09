"""Agent retrieval, configuration update, and cloning management service."""
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from db import get_db
from utils.validators import sanitize_text


def get_agent_by_id(agent_id: str) -> Optional[Dict[str, Any]]:
    """Fetch a single agent definition with parsed tools list."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM agents WHERE id = ?", (agent_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["tools"] = json.loads(d.get("tools_json") or "[]")
    return d


def update_agent_config(agent_id: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update mutable configuration fields on an existing agent."""
    existing = get_agent_by_id(agent_id)
    if not existing:
        return None

    name = sanitize_text(payload.get("name", existing["name"]), max_length=120) or existing["name"]
    role = sanitize_text(payload.get("role", existing["role"]), max_length=80) or existing["role"]
    model = sanitize_text(payload.get("model", existing["model"]), max_length=80) or existing["model"]
    schedule = sanitize_text(payload.get("schedule", existing.get("schedule", "On-Demand")), max_length=80)
    system_prompt = sanitize_text(payload.get("system_prompt", existing.get("system_prompt", "")), max_length=4000)
    status = payload.get("status", existing["status"])
    if status not in ("Active", "Paused"):
        status = existing["status"]
    tools = payload.get("tools", existing["tools"])
    if not isinstance(tools, list):
        tools = existing["tools"]

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE agents
        SET name = ?, role = ?, model = ?, status = ?, schedule = ?, system_prompt = ?, tools_json = ?
        WHERE id = ?
        """,
        (name, role, model, status, schedule, system_prompt, json.dumps(tools), agent_id),
    )
    conn.commit()
    conn.close()
    return get_agent_by_id(agent_id)


def clone_agent(agent_id: str, user_id: str, new_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Duplicate an existing agent definition under a new ID with zero executions."""
    source = get_agent_by_id(agent_id)
    if not source:
        return None

    clone_id = f"agent_{uuid.uuid4().hex[:8]}"
    clone_name = sanitize_text(new_name, max_length=120) if new_name else f"{source['name']} (Copy)"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO agents (id, workspace_id, user_id, name, role, model, status, executions_count, schedule, system_prompt, tools_json, last_run, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'Active', 0, ?, ?, ?, 'Never', ?)
        """,
        (
            clone_id,
            source.get("workspace_id", "ws_enterprise_1"),
            user_id,
            clone_name,
            source["role"],
            source["model"],
            source.get("schedule", "On-Demand"),
            source.get("system_prompt", ""),
            json.dumps(source["tools"]),
            now,
        ),
    )
    conn.commit()
    conn.close()
    return get_agent_by_id(clone_id)
