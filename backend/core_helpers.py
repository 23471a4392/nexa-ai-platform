"""Shared request authentication, SSE broadcasting, notification, and audit helpers."""
from __future__ import annotations

import json
import queue
import threading
import uuid
from datetime import datetime, timezone
from flask import request

from db import get_db
from services.token_service import validate_session_token

# In-memory token map fallback for legacy sessions: { token: user_id }
SESSIONS = {}

# Server-Sent Events (SSE) notification broker: { user_id: [Queue, ...] }
SSE_SUBSCRIBERS = {}
SSE_LOCK = threading.Lock()


def broadcast_event(event_type: str, data: dict, recipient_id: str = None) -> None:
    """Dispatch real-time event to SSE subscribers."""
    with SSE_LOCK:
        msg = f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
        for uid, q_list in list(SSE_SUBSCRIBERS.items()):
            if recipient_id is None or recipient_id == 'all' or recipient_id == uid:
                for q in q_list:
                    try:
                        q.put_nowait(msg)
                    except queue.Full:
                        pass


def get_current_user():
    """Extract authenticated user from Authorization header or session token query."""
    auth_header = request.headers.get('Authorization', '')
    token = ''
    if auth_header.startswith('Bearer '):
        token = auth_header[7:].strip()
    elif 'token' in request.args:
        token = request.args['token']

    user_id = validate_session_token(token) if token else None
    if not user_id and token:
        user_id = SESSIONS.get(token)
    if not user_id:
        if token:
            return None
        user_id = request.headers.get('X-User-Id', 'u_admin')

    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    row = cur.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def create_notification(conn, recipient_id, sender_id, title, message, notif_type='info'):
    """Persist an in-app notification and emit it over active SSE streams."""
    notif_id = f"notif_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO notifications (id, workspace_id, recipient_id, sender_id, title, message, notif_type, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
        ''',
        (notif_id, 'ws_enterprise_1', recipient_id, sender_id, title, message, notif_type, now),
    )

    broadcast_event(
        'notification',
        {
            'id': notif_id,
            'title': title,
            'message': message,
            'notif_type': notif_type,
            'recipient_id': recipient_id,
            'time': 'Just now',
        },
        recipient_id=recipient_id,
    )


def log_audit(conn, user_id, user_name, action, details):
    """Record a workspace audit trail event."""
    audit_id = f"audit_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO audit_logs (id, workspace_id, user_id, user_name, action, details, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''',
        (audit_id, 'ws_enterprise_1', user_id, user_name, action, details, now),
    )
