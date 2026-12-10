"""Marketplace plugin catalog and workspace installation state manager."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db

PLUGIN_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "slack-notifier",
        "name": "Slack Alert Bridge",
        "category": "Notifications",
        "version": "1.4.0",
        "publisher": "NexaAI Official",
        "description": "Streams critical task assignments and guardrail alerts into Slack channels.",
    },
    {
        "id": "github-pr-auditor",
        "name": "GitHub PR Security Auditor",
        "category": "Engineering",
        "version": "2.1.0",
        "publisher": "NexaAI Official",
        "description": "Automated code-review and secret-scanning agent integration for pull requests.",
    },
    {
        "id": "postgres-rag-connector",
        "name": "PostgreSQL / pgvector Sync",
        "category": "Data & RAG",
        "version": "1.8.2",
        "publisher": "NexaAI Data",
        "description": "Synchronizes external relational knowledge bases into NexaAI vector chunks.",
    },
    {
        "id": "jira-task-sync",
        "name": "Jira Bidirectional Work Sync",
        "category": "Operations",
        "version": "1.2.0",
        "publisher": "Atlassian Partner",
        "description": "Mirrors role-based NexaAI work items with Jira sprint boards.",
    },
    {
        "id": "soc2-compliance-pack",
        "name": "SOC2 Compliance Policy Pack",
        "category": "Security",
        "version": "3.0.1",
        "publisher": "NexaAI Trust",
        "description": "Pre-built PII redaction rules, audit log exporters, and guardrail benchmarks.",
    },
]

CATALOG_MAP = {p["id"]: p for p in PLUGIN_CATALOG}


def list_marketplace_plugins(category: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return marketplace catalog enriched with workspace install/enabled status."""
    conn = get_db()
    rows = conn.execute("SELECT * FROM installed_plugins").fetchall()
    conn.close()
    installed_map = {r["plugin_id"]: dict(r) for r in rows}

    items: List[Dict[str, Any]] = []
    for p in PLUGIN_CATALOG:
        if category and category.lower() != "all" and p["category"].lower() != category.lower():
            continue
        inst = installed_map.get(p["id"])
        entry = dict(p)
        entry["installed"] = inst is not None
        entry["enabled"] = bool(inst["enabled"]) if inst else False
        entry["installed_at"] = inst["installed_at"] if inst else None
        items.append(entry)
    return items


def install_plugin(plugin_id: str, user_id: str, config_dict: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Install or update a catalog plugin in the workspace."""
    if plugin_id not in CATALOG_MAP:
        return None
    now = datetime.now(timezone.utc).isoformat()
    conn = get_db()
    conn.execute(
        """
        INSERT OR REPLACE INTO installed_plugins (plugin_id, enabled, config_json, installed_by, installed_at)
        VALUES (?, 1, ?, ?, ?)
        """,
        (plugin_id, json.dumps(config_dict or {}), user_id, now),
    )
    conn.commit()
    conn.close()
    item = dict(CATALOG_MAP[plugin_id])
    item.update({"installed": True, "enabled": True, "installed_at": now})
    return item


def toggle_plugin(plugin_id: str) -> Optional[bool]:
    conn = get_db()
    row = conn.execute("SELECT enabled FROM installed_plugins WHERE plugin_id = ?", (plugin_id,)).fetchone()
    if not row:
        conn.close()
        return None
    new_val = 0 if row["enabled"] else 1
    conn.execute("UPDATE installed_plugins SET enabled = ? WHERE plugin_id = ?", (new_val, plugin_id))
    conn.commit()
    conn.close()
    return bool(new_val)


def uninstall_plugin(plugin_id: str) -> bool:
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM installed_plugins WHERE plugin_id = ?", (plugin_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted
