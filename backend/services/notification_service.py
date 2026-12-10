"""Notification management service for unread counts, deletion, and bulk clearing."""
from typing import Dict

from db import get_db


def get_unread_count(user_id: str) -> int:
    """Count unread notifications targeted at user_id or broadcast to 'all'."""
    conn = get_db()
    cnt = conn.execute(
        "SELECT COUNT(*) FROM notifications WHERE (recipient_id = ? OR recipient_id = 'all') AND is_read = 0",
        (user_id,),
    ).fetchone()[0]
    conn.close()
    return int(cnt)


def delete_notification(notif_id: str, user_id: str) -> bool:
    """Delete a notification visible to the requesting user."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM notifications WHERE id = ? AND (recipient_id = ? OR recipient_id = 'all')",
        (notif_id, user_id),
    )
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def clear_user_notifications(user_id: str) -> Dict[str, int]:
    """Delete personal notifications and mark global broadcasts read for the user."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM notifications WHERE recipient_id = ?", (user_id,))
    deleted = cur.rowcount
    cur.execute("UPDATE notifications SET is_read = 1 WHERE recipient_id = 'all'")
    conn.commit()
    conn.close()
    return {"deleted_personal": deleted}
