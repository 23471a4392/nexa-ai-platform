"""Task collaboration comments, detail lookup, and update workflow service."""
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from utils.validators import sanitize_text, validate_enum


def get_task_detail(task_id: str) -> Optional[Dict[str, Any]]:
    """Fetch a single task with assignee metadata and comments thread."""
    conn = get_db()
    cur = conn.cursor()
    row = cur.execute(
        """
        SELECT t.*, u1.name AS assignee_name, u2.name AS creator_name
        FROM tasks t
        LEFT JOIN users u1 ON t.assigned_to_user_id = u1.id
        LEFT JOIN users u2 ON t.created_by_user_id = u2.id
        WHERE t.id = ?
        """,
        (task_id,),
    ).fetchone()
    if not row:
        conn.close()
        return None
    task = dict(row)
    comments = cur.execute(
        "SELECT * FROM task_comments WHERE task_id = ? ORDER BY created_at ASC",
        (task_id,),
    ).fetchall()
    conn.close()
    task["comments"] = [dict(c) for c in comments]
    return task


def update_task_fields(task_id: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update task title, description, priority, status, assignee, or target role."""
    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        conn.close()
        return None
    existing = dict(row)

    title = sanitize_text(payload.get("title", existing["title"]), max_length=200) or existing["title"]
    description = sanitize_text(payload.get("description", existing.get("description", "")), max_length=2000)
    priority = validate_enum(payload.get("priority", existing["priority"]), ("Low", "Medium", "High", "Critical"), "priority", default=existing["priority"])
    status = validate_enum(payload.get("status", existing["status"]), ("Pending", "In Progress", "Completed", "Approved"), "status", default=existing["status"])
    assigned_to = sanitize_text(payload.get("assigned_to_user_id", existing.get("assigned_to_user_id", "")), max_length=64)
    target_role = validate_enum(payload.get("target_role", existing.get("target_role", "member")), ("admin", "engineer", "knowledge_manager", "operator", "member"), "target_role", default="member")
    now = datetime.now(timezone.utc).isoformat()

    cur.execute(
        """
        UPDATE tasks
        SET title = ?, description = ?, priority = ?, status = ?, assigned_to_user_id = ?, target_role = ?, updated_at = ?
        WHERE id = ?
        """,
        (title, description, priority, status, assigned_to, target_role, now, task_id),
    )
    conn.commit()
    conn.close()
    return get_task_detail(task_id)


def add_task_comment(task_id: str, user_id: str, author_name: str, body: str) -> Optional[Dict[str, Any]]:
    """Append a sanitized collaboration comment to a task."""
    cleaned = sanitize_text(body, max_length=1500)
    if not cleaned:
        raise ValueError("Comment body is required")

    conn = get_db()
    cur = conn.cursor()
    if not cur.execute("SELECT id FROM tasks WHERE id = ?", (task_id,)).fetchone():
        conn.close()
        return None

    comment_id = f"tcmt_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()
    cur.execute(
        """
        INSERT INTO task_comments (id, task_id, user_id, author_name, body, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (comment_id, task_id, user_id, author_name, cleaned, now),
    )
    conn.commit()
    conn.close()
    return {
        "id": comment_id,
        "task_id": task_id,
        "user_id": user_id,
        "author_name": author_name,
        "body": cleaned,
        "created_at": now,
    }


def list_task_comments(task_id: str) -> Optional[List[Dict[str, Any]]]:
    conn = get_db()
    if not conn.execute("SELECT id FROM tasks WHERE id = ?", (task_id,)).fetchone():
        conn.close()
        return None
    rows = conn.execute("SELECT * FROM task_comments WHERE task_id = ? ORDER BY created_at ASC", (task_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
