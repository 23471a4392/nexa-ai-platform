"""Workspace feature flags manager with role gating and deterministic percentage rollouts."""
import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from utils.validators import sanitize_text

DEFAULT_FLAGS = [
    ("hybrid_rag_v2", "Hybrid BM25 + semantic vector retrieval with inline citations", 1, 100, []),
    ("pii_auto_redaction", "Automatic PII detection & masking on document uploads", 1, 100, ["admin", "knowledge_manager"]),
    ("agent_dag_workflows", "Multi-step DAG workflow orchestration studio", 1, 100, ["admin", "engineer"]),
    ("experimental_eval_matrix", "Side-by-side LLM prompt evaluation benchmark matrix", 1, 50, []),
]


def ensure_default_flags() -> None:
    conn = get_db()
    cnt = conn.execute("SELECT COUNT(*) FROM feature_flags").fetchone()[0]
    if cnt == 0:
        now = datetime.now(timezone.utc).isoformat()
        conn.executemany(
            """
            INSERT INTO feature_flags (flag_key, description, enabled, rollout_pct, allowed_roles_json, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [(k, desc, en, pct, json.dumps(roles), now) for k, desc, en, pct, roles in DEFAULT_FLAGS],
        )
        conn.commit()
    conn.close()


def list_feature_flags() -> List[Dict[str, Any]]:
    ensure_default_flags()
    conn = get_db()
    rows = conn.execute("SELECT * FROM feature_flags ORDER BY flag_key ASC").fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["enabled"] = bool(d["enabled"])
        d["allowed_roles"] = json.loads(d.pop("allowed_roles_json", None) or "[]")
        out.append(d)
    return out


def upsert_feature_flag(
    flag_key: str,
    enabled: bool = True,
    rollout_pct: int = 100,
    allowed_roles: Optional[List[str]] = None,
    description: str = "",
) -> Dict[str, Any]:
    ensure_default_flags()
    clean_key = sanitize_text(flag_key, max_length=80).lower().replace(" ", "_")
    if not clean_key:
        raise ValueError("flag_key is required")
    pct = max(0, min(100, int(rollout_pct)))
    roles = [str(r).strip() for r in (allowed_roles or []) if str(r).strip()]
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    conn.execute(
        """
        INSERT OR REPLACE INTO feature_flags (flag_key, description, enabled, rollout_pct, allowed_roles_json, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (clean_key, sanitize_text(description, max_length=300), int(bool(enabled)), pct, json.dumps(roles), now),
    )
    conn.commit()
    conn.close()
    return {
        "flag_key": clean_key,
        "description": description,
        "enabled": bool(enabled),
        "rollout_pct": pct,
        "allowed_roles": roles,
        "updated_at": now,
    }


def evaluate_flag(flag_key: str, user_id: str = "u_admin", user_role: str = "member") -> Dict[str, Any]:
    """Deterministically evaluate whether a feature flag is active for a given user and role."""
    ensure_default_flags()
    conn = get_db()
    row = conn.execute("SELECT * FROM feature_flags WHERE flag_key = ?", (flag_key,)).fetchone()
    conn.close()
    if not row:
        return {"flag_key": flag_key, "active": False, "reason": "unknown_flag"}

    if not row["enabled"]:
        return {"flag_key": flag_key, "active": False, "reason": "disabled"}

    allowed_roles = json.loads(row["allowed_roles_json"] or "[]")
    if allowed_roles and user_role not in allowed_roles:
        return {"flag_key": flag_key, "active": False, "reason": "role_restricted"}

    pct = int(row["rollout_pct"])
    if pct >= 100:
        return {"flag_key": flag_key, "active": True, "reason": "full_rollout"}
    if pct <= 0:
        return {"flag_key": flag_key, "active": False, "reason": "zero_rollout"}

    bucket = int(hashlib.sha256(f"{flag_key}:{user_id}".encode("utf-8")).hexdigest()[:8], 16) % 100
    active = bucket < pct
    return {"flag_key": flag_key, "active": active, "bucket": bucket, "rollout_pct": pct}
