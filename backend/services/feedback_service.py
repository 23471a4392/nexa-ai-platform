"""User feedback collection and AI response quality summary service."""
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from db import get_db
from utils.validators import sanitize_text


def submit_message_feedback(
    message_id: str,
    user_id: str,
    rating: str,
    comment: str = "",
) -> Optional[Dict[str, Any]]:
    """Record or update thumbs-up/down feedback on an AI response message."""
    norm_rating = str(rating or "").strip().lower()
    if norm_rating not in ("up", "down"):
        raise ValueError("Rating must be 'up' or 'down'")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM messages WHERE id = ?", (message_id,))
    if not cur.fetchone():
        conn.close()
        return None

    clean_comment = sanitize_text(comment, max_length=500)
    now = datetime.now(timezone.utc).isoformat()
    cur.execute("SELECT id FROM message_feedback WHERE message_id = ? AND user_id = ?", (message_id, user_id))
    existing = cur.fetchone()
    if existing:
        fb_id = existing["id"]
        cur.execute(
            "UPDATE message_feedback SET rating = ?, comment = ?, created_at = ? WHERE id = ?",
            (norm_rating, clean_comment, now, fb_id),
        )
    else:
        fb_id = f"fb_{uuid.uuid4().hex[:8]}"
        cur.execute(
            """
            INSERT INTO message_feedback (id, message_id, user_id, rating, comment, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (fb_id, message_id, user_id, norm_rating, clean_comment, now),
        )
    conn.commit()
    conn.close()
    return {
        "id": fb_id,
        "message_id": message_id,
        "user_id": user_id,
        "rating": norm_rating,
        "comment": clean_comment,
        "created_at": now,
    }


def get_feedback_summary() -> Dict[str, Any]:
    """Compute aggregate positive/negative counts and satisfaction rate across messages."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT rating, COUNT(*) AS cnt FROM message_feedback GROUP BY rating")
    counts = {r["rating"]: r["cnt"] for r in cur.fetchall()}
    cur.execute("SELECT * FROM message_feedback ORDER BY created_at DESC LIMIT 20")
    recent = [dict(r) for r in cur.fetchall()]
    conn.close()

    pos = counts.get("up", 0)
    neg = counts.get("down", 0)
    total = pos + neg
    rate = round((pos / total) * 100.0, 2) if total > 0 else 100.0
    return {
        "total": total,
        "positive": pos,
        "negative": neg,
        "satisfaction_rate": rate,
        "recent": recent,
    }
