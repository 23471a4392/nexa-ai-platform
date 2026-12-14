"""Contact inquiry persistence and operator triage service."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from db import get_db
from middleware.errors import APIError
from utils.validators import sanitize_text, validate_email, validate_enum, validate_non_empty_str

VALID_INQUIRY_STATUSES = ("New", "In Review", "Resolved", "Archived")


def submit_contact_inquiry(
    name: str,
    email: str,
    message: str,
    company: str = "",
    topic: str = "General",
) -> Dict[str, object]:
    """Validate and persist a contact inquiry from the landing portal."""
    clean_name = validate_non_empty_str(name, "name", max_length=120)
    clean_email = validate_email(email)
    clean_message = validate_non_empty_str(message, "message", max_length=4000)
    clean_company = sanitize_text(str(company or "").strip(), max_length=160)
    clean_topic = sanitize_text(str(topic or "General").strip(), max_length=80) or "General"

    inquiry_id = f"inq_{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc).isoformat()
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO contact_inquiries (id, name, email, company, topic, message, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'New', ?)
        """,
        (inquiry_id, clean_name, clean_email, clean_company, clean_topic, clean_message, now),
    )
    conn.commit()
    cur.execute("SELECT * FROM contact_inquiries WHERE id = ?", (inquiry_id,))
    row = dict(cur.fetchone())
    conn.close()
    return row


def list_contact_inquiries(status: Optional[str] = None, limit: int = 50) -> List[Dict[str, object]]:
    """Return contact inquiries ordered newest first, optionally filtered by status."""
    conn = get_db()
    cur = conn.cursor()
    if status:
        validate_enum(status, VALID_INQUIRY_STATUSES, "status")
        cur.execute(
            "SELECT * FROM contact_inquiries WHERE status = ? ORDER BY created_at DESC LIMIT ?",
            (status, max(1, min(int(limit), 200))),
        )
    else:
        cur.execute(
            "SELECT * FROM contact_inquiries ORDER BY created_at DESC LIMIT ?",
            (max(1, min(int(limit), 200)),),
        )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def update_inquiry_status(inquiry_id: str, status: str) -> Dict[str, object]:
    """Update triage status for an existing contact inquiry."""
    valid_status = validate_enum(status, VALID_INQUIRY_STATUSES, "status")
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE contact_inquiries SET status = ? WHERE id = ?", (valid_status, inquiry_id))
    if cur.rowcount == 0:
        conn.close()
        raise APIError("Contact inquiry not found", status_code=404, code="NOT_FOUND")
    conn.commit()
    cur.execute("SELECT * FROM contact_inquiries WHERE id = ?", (inquiry_id,))
    row = dict(cur.fetchone())
    conn.close()
    return row
