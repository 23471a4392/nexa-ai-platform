"""Audit trail filtering, pagination, and compliance export service."""
import csv
import io
import json
from typing import Any, Dict, List, Optional, Tuple

from db import get_db


def query_audit_logs(
    action: Optional[str] = None,
    user_id: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 25,
    offset: int = 0,
) -> Dict[str, Any]:
    """Query audit logs with optional action, user_id, and text filters plus pagination."""
    where_clauses: List[str] = ["1=1"]
    params: List[Any] = []

    if action and action.lower() != "all":
        where_clauses.append("UPPER(action) = ?")
        params.append(action.strip().upper())
    if user_id:
        where_clauses.append("user_id = ?")
        params.append(user_id.strip())
    if search:
        like = f"%{search.strip().lower()}%"
        where_clauses.append("(LOWER(details) LIKE ? OR LOWER(user_name) LIKE ? OR LOWER(action) LIKE ?)")
        params.extend([like, like, like])

    where_sql = " AND ".join(where_clauses)
    lim = max(1, min(200, int(limit)))
    off = max(0, int(offset))

    conn = get_db()
    cur = conn.cursor()
    total = cur.execute(f"SELECT COUNT(*) FROM audit_logs WHERE {where_sql}", params).fetchone()[0]
    rows = cur.execute(
        f"SELECT * FROM audit_logs WHERE {where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
        [*params, lim, off],
    ).fetchall()
    conn.close()

    return {
        "total": total,
        "limit": lim,
        "offset": off,
        "logs": [dict(r) for r in rows],
    }


def export_audit_logs(fmt: str = "csv", action: Optional[str] = None) -> Tuple[str, str, str]:
    """Export audit trail in CSV or JSON format for SOC2 compliance."""
    fmt_norm = (fmt or "csv").strip().lower()
    if fmt_norm not in ("csv", "json"):
        raise ValueError("Unsupported format. Expected 'csv' or 'json'.")

    result = query_audit_logs(action=action, limit=200, offset=0)
    logs = result["logs"]

    if fmt_norm == "json":
        return json.dumps(result, indent=2), "application/json", "nexa_audit_logs.json"

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "workspace_id", "user_id", "user_name", "action", "details", "created_at"])
    for r in logs:
        writer.writerow([r["id"], r["workspace_id"], r["user_id"], r["user_name"], r["action"], r["details"], r["created_at"]])
    return buf.getvalue(), "text/csv; charset=utf-8", "nexa_audit_logs.csv"
