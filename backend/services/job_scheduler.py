"""Cron-expression validator and scheduled background job queue manager."""
import json
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from services.agent_runner import execute_agent_task
from services.retriever import ensure_all_documents_indexed
from services.workflow_engine import execute_workflow
from utils.validators import sanitize_text

CRON_FIELD_RE = re.compile(r"^(\*|\d+(-\d+)?)(/\d+)?(,(\*|\d+(-\d+)?)(/\d+)?)*$")


def validate_cron_expression(expr: str) -> str:
    """Validate a standard 5-field cron expression and return normalized form."""
    cleaned = " ".join((expr or "").strip().split())
    parts = cleaned.split(" ")
    if len(parts) != 5:
        raise ValueError("Cron expression must have exactly 5 fields (minute hour day month weekday)")
    for part in parts:
        if not CRON_FIELD_RE.match(part):
            raise ValueError(f"Invalid cron field '{part}'")
    try:
        from croniter import croniter
        if not croniter.is_valid(cleaned):
            raise ValueError(f"Invalid cron schedule '{cleaned}'")
    except ImportError:
        pass
    return cleaned


def compute_next_run(cron_expr: str, base_time: Optional[datetime] = None) -> str:
    """Compute next scheduled UTC ISO timestamp for a 5-field cron expression."""
    now = base_time or datetime.now(timezone.utc)
    try:
        from croniter import croniter
        itr = croniter(cron_expr, now)
        return itr.get_next(datetime).astimezone(timezone.utc).isoformat()
    except ImportError:
        return (now + timedelta(hours=1)).isoformat()


def create_scheduled_job(
    name: str,
    cron_expr: str,
    target_type: str,
    target_id: str,
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Validate cron schedule and persist a new recurring job."""
    norm_cron = validate_cron_expression(cron_expr)
    if target_type not in ("agent", "workflow", "reindex"):
        raise ValueError("target_type must be one of: agent, workflow, reindex")

    job_id = f"job_{uuid.uuid4().hex[:8]}"
    clean_name = sanitize_text(name, max_length=120) or "Scheduled Task"
    now = datetime.now(timezone.utc)
    next_run = compute_next_run(norm_cron, now)

    conn = get_db()
    conn.execute(
        """
        INSERT INTO scheduled_jobs (id, name, cron_expr, target_type, target_id, payload_json, enabled, next_run_at, last_run_at, runs_count, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 1, ?, NULL, 0, ?)
        """,
        (job_id, clean_name, norm_cron, target_type, target_id, json.dumps(payload or {}), next_run, now.isoformat()),
    )
    conn.commit()
    conn.close()
    return {
        "id": job_id,
        "name": clean_name,
        "cron_expr": norm_cron,
        "target_type": target_type,
        "target_id": target_id,
        "enabled": True,
        "next_run_at": next_run,
        "runs_count": 0,
    }


def list_scheduled_jobs() -> List[Dict[str, Any]]:
    conn = get_db()
    rows = conn.execute("SELECT * FROM scheduled_jobs ORDER BY created_at DESC").fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["payload"] = json.loads(d.pop("payload_json", None) or "{}")
        d["enabled"] = bool(d["enabled"])
        out.append(d)
    return out


def toggle_scheduled_job(job_id: str) -> Optional[bool]:
    conn = get_db()
    row = conn.execute("SELECT enabled FROM scheduled_jobs WHERE id = ?", (job_id,)).fetchone()
    if not row:
        conn.close()
        return None
    new_val = 0 if row["enabled"] else 1
    conn.execute("UPDATE scheduled_jobs SET enabled = ? WHERE id = ?", (new_val, job_id))
    conn.commit()
    conn.close()
    return bool(new_val)


def trigger_scheduled_job(job_id: str, user_id: str = "u_operator") -> Optional[Dict[str, Any]]:
    """Execute a scheduled job immediately and update run timestamps."""
    conn = get_db()
    row = conn.execute("SELECT * FROM scheduled_jobs WHERE id = ?", (job_id,)).fetchone()
    if not row:
        conn.close()
        return None
    job = dict(row)
    conn.close()

    payload = json.loads(job.get("payload_json") or "{}")
    task_text = str(payload.get("task", f"Scheduled execution for {job['name']}"))

    if job["target_type"] == "agent":
        outcome = execute_agent_task(job["target_id"], user_id, "Scheduler", task_text)
    elif job["target_type"] == "workflow":
        outcome = execute_workflow(job["target_id"], task_text, user_id, "Scheduler")
    else:
        count = ensure_all_documents_indexed()
        outcome = {"status": "completed", "indexed_documents": count}

    now = datetime.now(timezone.utc)
    next_run = compute_next_run(job["cron_expr"], now)
    conn = get_db()
    conn.execute(
        "UPDATE scheduled_jobs SET last_run_at = ?, next_run_at = ?, runs_count = runs_count + 1 WHERE id = ?",
        (now.isoformat(), next_run, job_id),
    )
    conn.commit()
    conn.close()
    return {"job_id": job_id, "status": "triggered", "next_run_at": next_run, "outcome": outcome}


def delete_scheduled_job(job_id: str) -> bool:
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM scheduled_jobs WHERE id = ?", (job_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted
