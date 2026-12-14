"""Role-based tasks, comments, notifications, and Server-Sent Events (SSE) routes."""
from __future__ import annotations

import json
import queue
import uuid
from datetime import datetime, timezone
from flask import Blueprint, Response, jsonify, request

from core_helpers import SSE_LOCK, SSE_SUBSCRIBERS, create_notification, get_current_user, log_audit
from db import get_db
from services.notification_service import clear_user_notifications, delete_notification, get_unread_count
from services.task_service import add_task_comment, get_task_detail, list_task_comments, update_task_fields
from utils.validators import sanitize_text, validate_enum

tasks_notifications_bp = Blueprint("tasks_notifications_bp", __name__)


@tasks_notifications_bp.get('/api/tasks')
def list_tasks():
    user = get_current_user() or {'id': 'u_admin', 'role': 'admin'}
    status_filter = request.args.get('status', '').strip().lower()
    priority_filter = request.args.get('priority', '').strip().lower()
    conn = get_db()
    cur = conn.cursor()

    if user['role'] in ['admin', 'operator']:
        cur.execute('''
            SELECT t.*, 
                   u1.name as assignee_name, u1.role as assignee_role, u1.avatar_photo as assignee_photo,
                   u2.name as creator_name
            FROM tasks t
            LEFT JOIN users u1 ON t.assigned_to_user_id = u1.id
            LEFT JOIN users u2 ON t.created_by_user_id = u2.id
            ORDER BY t.created_at DESC
        ''')
    else:
        cur.execute('''
            SELECT t.*, 
                   u1.name as assignee_name, u1.role as assignee_role, u1.avatar_photo as assignee_photo,
                   u2.name as creator_name
            FROM tasks t
            LEFT JOIN users u1 ON t.assigned_to_user_id = u1.id
            LEFT JOIN users u2 ON t.created_by_user_id = u2.id
            WHERE t.assigned_to_user_id = ? OR t.target_role = ? OR t.created_by_user_id = ?
            ORDER BY t.created_at DESC
        ''', (user['id'], user['role'], user['id']))

    tasks = []
    for r in cur.fetchall():
        d = dict(r)
        if status_filter and status_filter != 'all' and d['status'].lower() != status_filter:
            continue
        if priority_filter and priority_filter != 'all' and d['priority'].lower() != priority_filter:
            continue
        tasks.append(d)
    conn.close()
    return jsonify(tasks)


@tasks_notifications_bp.get('/api/tasks/<task_id>')
def get_task_endpoint(task_id):
    detail = get_task_detail(task_id)
    if not detail:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(detail)


@tasks_notifications_bp.patch('/api/tasks/<task_id>')
def patch_task_endpoint(task_id):
    data = request.get_json(silent=True) or {}
    updated = update_task_fields(task_id, data)
    if not updated:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"status": "success", "task": updated})


@tasks_notifications_bp.get('/api/tasks/<task_id>/comments')
def list_task_comments_endpoint(task_id):
    comments = list_task_comments(task_id)
    if comments is None:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"task_id": task_id, "count": len(comments), "comments": comments})


@tasks_notifications_bp.post('/api/tasks/<task_id>/comments')
def add_task_comment_endpoint(task_id):
    user = get_current_user() or {'id': 'u_admin', 'name': 'Nagaphani Sree'}
    data = request.get_json(silent=True) or {}
    try:
        comment = add_task_comment(task_id, user['id'], user.get('name', 'User'), data.get('body', ''))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    if not comment:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"status": "success", "comment": comment}), 201


@tasks_notifications_bp.post('/api/tasks')
def create_task():
    user = get_current_user() or {'id': 'u_admin', 'name': 'Nagaphani Sree', 'role': 'admin'}
    data = request.get_json(silent=True) or {}
    title = sanitize_text(data.get('title', ''), max_length=200)
    description = sanitize_text(data.get('description', ''), max_length=2000)
    assigned_to = sanitize_text(data.get('assigned_to_user_id', ''), max_length=64)
    priority = validate_enum(data.get('priority', 'Medium'), ('Low', 'Medium', 'High', 'Critical'), 'priority', default='Medium')
    target_role = validate_enum(
        data.get('target_role', 'member'),
        ('admin', 'engineer', 'knowledge_manager', 'operator', 'member'),
        'target_role',
        default='member',
    )

    if not title:
        return jsonify({"error": "Task title is required"}), 400

    task_id = f"task_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO tasks (id, workspace_id, title, description, assigned_to_user_id, created_by_user_id, target_role, priority, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?)
        ''',
        (task_id, 'ws_enterprise_1', title, description, assigned_to, user['id'], target_role, priority, now, now),
    )

    if assigned_to:
        create_notification(conn, assigned_to, user['id'], 'New Task Assigned', f"You were assigned: {title} ({priority} Priority)", 'info')
    else:
        create_notification(conn, 'all', user['id'], 'New Team Work Item', f"New task created: {title}", 'info')

    log_audit(conn, user['id'], user['name'], 'TASK_CREATE', f"Created task {title} assigned to {assigned_to or 'team'}")
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "id": task_id, "title": title}), 201


@tasks_notifications_bp.put('/api/tasks/<task_id>/status')
def update_task_status(task_id):
    user = get_current_user() or {'id': 'u_admin', 'name': 'Nagaphani Sree'}
    data = request.get_json(silent=True) or {}
    new_status = data.get('status', 'In Progress')

    now = datetime.now(timezone.utc).isoformat()
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
    task = cur.fetchone()
    if not task:
        conn.close()
        return jsonify({"error": "Task not found"}), 404

    cur.execute('UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?', (new_status, now, task_id))

    if task['created_by_user_id'] and task['created_by_user_id'] != user['id']:
        create_notification(conn, task['created_by_user_id'], user['id'], 'Task Status Updated', f"{user['name']} changed '{task['title']}' to {new_status}", 'success')

    log_audit(conn, user['id'], user['name'], 'TASK_UPDATE', f"Updated task {task['title']} status to {new_status}")
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "task_id": task_id, "new_status": new_status})


@tasks_notifications_bp.delete('/api/tasks/<task_id>')
def delete_task(task_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": task_id})


@tasks_notifications_bp.get('/api/notifications')
def list_notifications():
    user = get_current_user() or {'id': 'u_admin'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM notifications WHERE recipient_id = ? OR recipient_id = "all" ORDER BY created_at DESC LIMIT 30', (user['id'],))
    notifs = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(notifs)


@tasks_notifications_bp.put('/api/notifications/<notif_id>/read')
def mark_notification_read(notif_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE notifications SET is_read = 1 WHERE id = ?', (notif_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "id": notif_id})


@tasks_notifications_bp.post('/api/notifications/mark-all-read')
def mark_all_notifications_read():
    user = get_current_user() or {'id': 'u_admin'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE notifications SET is_read = 1 WHERE recipient_id = ? OR recipient_id = "all"', (user['id'],))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})


@tasks_notifications_bp.get('/api/notifications/unread-count')
def unread_notifications_count_endpoint():
    user = get_current_user() or {'id': 'u_admin'}
    return jsonify({"user_id": user['id'], "unread_count": get_unread_count(user['id'])})


@tasks_notifications_bp.post('/api/notifications/clear')
def clear_notifications_endpoint():
    user = get_current_user() or {'id': 'u_admin'}
    res = clear_user_notifications(user['id'])
    return jsonify({"status": "success", **res})


@tasks_notifications_bp.delete('/api/notifications/<notif_id>')
def delete_notification_endpoint(notif_id):
    user = get_current_user() or {'id': 'u_admin'}
    if not delete_notification(notif_id, user['id']):
        return jsonify({"error": "Notification not found"}), 404
    return jsonify({"status": "success", "deleted": notif_id})


@tasks_notifications_bp.get('/api/notifications/stream')
def sse_notification_stream():
    """Server-Sent Events endpoint streaming real-time notifications to connected clients."""
    user = get_current_user() or {'id': 'u_admin'}
    uid = user['id']
    client_queue = queue.Queue(maxsize=50)

    with SSE_LOCK:
        if uid not in SSE_SUBSCRIBERS:
            SSE_SUBSCRIBERS[uid] = []
        SSE_SUBSCRIBERS[uid].append(client_queue)

    def event_stream():
        yield f"event: ping\ndata: {json.dumps({'status': 'connected', 'user_id': uid})}\n\n"
        try:
            while True:
                try:
                    msg = client_queue.get(timeout=20)
                    yield msg
                except queue.Empty:
                    yield "event: heartbeat\ndata: {}\n\n"
        finally:
            with SSE_LOCK:
                if uid in SSE_SUBSCRIBERS and client_queue in SSE_SUBSCRIBERS[uid]:
                    SSE_SUBSCRIBERS[uid].remove(client_queue)

    return Response(event_stream(), mimetype="text/event-stream")
