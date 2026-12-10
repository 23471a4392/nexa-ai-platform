"""Chat session management, pinning, transcript export, and full-text message search."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from db import get_db
from utils.validators import sanitize_text


def update_chat_metadata(
    chat_id: str,
    title: Optional[str] = None,
    pinned: Optional[bool] = None,
    model: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Update chat session title, pinned flag, or active model."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM chats WHERE id = ?", (chat_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None

    chat = dict(row)
    new_title = sanitize_text(title, max_length=160) if title is not None else chat["title"]
    if not new_title:
        new_title = chat["title"]
    new_pinned = int(bool(pinned)) if pinned is not None else int(chat.get("pinned") or 0)
    new_model = sanitize_text(model, max_length=80) if model is not None else chat["model"]
    now = datetime.now(timezone.utc).isoformat()

    cur.execute(
        "UPDATE chats SET title = ?, pinned = ?, model = ?, updated_at = ? WHERE id = ?",
        (new_title, new_pinned, new_model, now, chat_id),
    )
    conn.commit()
    cur.execute("SELECT * FROM chats WHERE id = ?", (chat_id,))
    updated = dict(cur.fetchone())
    conn.close()
    updated["pinned"] = bool(updated.get("pinned"))
    return updated


def export_chat_transcript(chat_id: str, fmt: str = "markdown") -> Optional[Tuple[str, str, str]]:
    """Export a chat conversation transcript as Markdown or JSON."""
    fmt_norm = (fmt or "markdown").strip().lower()
    if fmt_norm not in ("markdown", "md", "json"):
        raise ValueError("Unsupported format. Expected 'markdown' or 'json'.")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM chats WHERE id = ?", (chat_id,))
    chat_row = cur.fetchone()
    if not chat_row:
        conn.close()
        return None
    chat = dict(chat_row)
    cur.execute("SELECT * FROM messages WHERE chat_id = ? ORDER BY created_at ASC", (chat_id,))
    msgs = [dict(m) for m in cur.fetchall()]
    conn.close()

    if fmt_norm == "json":
        payload = json.dumps({"chat": chat, "messages": msgs}, indent=2)
        return payload, "application/json", f"{chat_id}_transcript.json"

    lines = [
        f"# {chat['title']}",
        f"- **Model:** {chat['model']}",
        f"- **Exported:** {datetime.now(timezone.utc).isoformat()}",
        "",
        "---",
        "",
    ]
    for m in msgs:
        speaker = "User" if m["sender"] == "user" else "NexaAI Copilot"
        lines.append(f"### {speaker} ({m['created_at']})")
        lines.append(m["text"])
        lines.append("")
    return "\n".join(lines), "text/markdown; charset=utf-8", f"{chat_id}_transcript.md"


def search_chat_messages(user_id: str, query: str, limit: int = 25) -> List[Dict[str, Any]]:
    """Search across chat titles and message bodies for a user."""
    cleaned = (query or "").strip()
    if not cleaned:
        return []
    like = f"%{cleaned.lower()}%"
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT m.id AS message_id, m.chat_id, m.sender, m.text, m.created_at,
               c.title AS chat_title, c.model
        FROM messages m
        JOIN chats c ON c.id = m.chat_id
        WHERE c.user_id = ? AND (LOWER(m.text) LIKE ? OR LOWER(c.title) LIKE ?)
        ORDER BY m.created_at DESC
        LIMIT ?
        """,
        (user_id, like, like, max(1, min(100, int(limit)))),
    )
    results = [dict(r) for r in cur.fetchall()]
    conn.close()
    return results
