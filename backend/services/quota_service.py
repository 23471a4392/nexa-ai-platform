"""Workspace token, agent, and document quota enforcement engine."""
from typing import Any, Dict, Optional

from db import get_db
from middleware.errors import APIError

TIER_LIMITS: Dict[str, Dict[str, Optional[int]]] = {
    "Starter": {"tokens": 50_000, "agents": 5, "documents": 10},
    "Pro": {"tokens": 500_000, "agents": 25, "documents": 500},
    "Enterprise": {"tokens": 5_000_000, "agents": None, "documents": None},
}


def get_quota_status(workspace_id: str = "ws_enterprise_1") -> Dict[str, Any]:
    """Compute live workspace quota limits, current usage, and utilization percentages."""
    conn = get_db()
    cur = conn.cursor()
    ws = cur.execute("SELECT * FROM workspaces WHERE id = ?", (workspace_id,)).fetchone()
    if not ws:
        conn.close()
        raise APIError("Workspace not found", status_code=404, code="workspace_not_found")
    ws_dict = dict(ws)
    doc_count = cur.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    agent_count = cur.execute("SELECT COUNT(*) FROM agents").fetchone()[0]
    conn.close()

    tier = ws_dict.get("tier", "Pro")
    limits = TIER_LIMITS.get(tier, TIER_LIMITS["Pro"])
    token_limit = int(ws_dict.get("token_limit") or limits["tokens"] or 500_000)
    tokens_used = int(ws_dict.get("tokens_used") or 0)
    remaining_tokens = max(0, token_limit - tokens_used)
    token_pct = round(min(100.0, (tokens_used / max(1, token_limit)) * 100.0), 2)

    return {
        "workspace_id": workspace_id,
        "tier": tier,
        "tokens": {
            "used": tokens_used,
            "limit": token_limit,
            "remaining": remaining_tokens,
            "utilization_pct": token_pct,
            "exceeded": tokens_used >= token_limit,
        },
        "agents": {
            "used": agent_count,
            "limit": limits["agents"],
            "exceeded": limits["agents"] is not None and agent_count >= limits["agents"],
        },
        "documents": {
            "used": doc_count,
            "limit": limits["documents"],
            "exceeded": limits["documents"] is not None and doc_count >= limits["documents"],
        },
    }


def check_token_quota(additional_tokens: int = 0, workspace_id: str = "ws_enterprise_1") -> Dict[str, Any]:
    """Raise 429 APIError if workspace token quota is exhausted."""
    status = get_quota_status(workspace_id)
    tokens = status["tokens"]
    if tokens["exceeded"] or tokens["used"] + max(0, int(additional_tokens)) > tokens["limit"]:
        raise APIError(
            f"Workspace token quota ({tokens['limit']}) exceeded on {status['tier']} tier",
            status_code=429,
            code="quota_exceeded",
            details=tokens,
        )
    return status


def check_resource_quota(resource: str, workspace_id: str = "ws_enterprise_1") -> Dict[str, Any]:
    """Raise 402 APIError if workspace tier cap for agents or documents has been reached."""
    status = get_quota_status(workspace_id)
    bucket = status.get(resource)
    if bucket and bucket.get("exceeded"):
        raise APIError(
            f"Workspace {resource} limit ({bucket['limit']}) reached for {status['tier']} tier. Upgrade plan to add more.",
            status_code=402,
            code="plan_limit_reached",
            details=bucket,
        )
    return status
