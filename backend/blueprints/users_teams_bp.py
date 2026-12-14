"""Users, team management, profile, and workspace metadata routes."""
from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request

from core_helpers import create_notification, get_current_user, log_audit
from db import get_db, hash_password
from services.rbac_service import enforce_permission
from services.team_service import deactivate_member, get_safe_user, update_member_role, update_own_profile

users_teams_bp = Blueprint("users_teams_bp", __name__)


@users_teams_bp.get('/api/users')
def list_users():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, email, name, role, role_title, initials, avatar_photo, COALESCE(is_active, 1) as is_active, created_at FROM users')
    users = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(users)


@users_teams_bp.get('/api/users/<user_id>')
def get_user_endpoint(user_id):
    u = get_safe_user(user_id)
    if not u:
        return jsonify({"error": "User not found"}), 404
    return jsonify(u)


@users_teams_bp.patch('/api/users/<user_id>/role')
def update_user_role_endpoint(user_id):
    actor = get_current_user()
    enforce_permission(actor, 'users:invite')
    data = request.get_json(silent=True) or {}
    updated = update_member_role(user_id, data.get('role', ''))
    if not updated:
        return jsonify({"error": "User not found"}), 404
    conn = get_db()
    log_audit(conn, actor['id'], actor['name'], 'USER_ROLE_UPDATE', f"Updated {updated['email']} role to {updated['role']}")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "user": updated})


@users_teams_bp.post('/api/users/<user_id>/deactivate')
def deactivate_user_endpoint(user_id):
    actor = get_current_user()
    enforce_permission(actor, 'users:invite')
    updated = deactivate_member(user_id, actor['id'])
    if not updated:
        return jsonify({"error": "User not found"}), 404
    conn = get_db()
    log_audit(conn, actor['id'], actor['name'], 'USER_DEACTIVATE', f"Deactivated user {updated['email']}")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "user": updated})


@users_teams_bp.put('/api/users/me/profile')
def update_own_profile_endpoint():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    updated = update_own_profile(
        user['id'],
        name=data.get('name'),
        role_title=data.get('role_title'),
        avatar_photo=data.get('avatar_photo'),
    )
    return jsonify({"status": "success", "user": updated})


@users_teams_bp.post('/api/users/invite')
def invite_user():
    user = get_current_user()
    if not user or user['role'] != 'admin':
        return jsonify({"error": "Only administrators can invite users"}), 403

    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    role = data.get('role', 'member').strip()

    if not name or not email:
        return jsonify({"error": "Name and email are required"}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM users WHERE email = ?', (email,))
    if cur.fetchone():
        conn.close()
        return jsonify({"error": "User with this email already exists"}), 409

    user_id = f"u_{uuid.uuid4().hex[:8]}"
    initials = "".join([part[0].upper() for part in name.split() if part])[:2] or "U"
    now = datetime.now(timezone.utc).isoformat()
    role_titles = {
        'admin': 'Platform Administrator',
        'engineer': 'AI Systems Engineer',
        'knowledge_manager': 'Knowledge & RAG Specialist',
        'operator': 'Operations & Support Lead',
        'member': 'Enterprise Solutions Analyst',
    }
    role_title = role_titles.get(role, 'Enterprise Member')
    temporary_credential = (data.get('password') or '').strip() or secrets.token_urlsafe(16)
    photo = 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80'

    cur.execute(
        '''
        INSERT INTO users (id, email, password_hash, name, role, role_title, initials, avatar_photo, workspace_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''',
        (user_id, email, hash_password(temporary_credential), name, role, role_title, initials, photo, 'ws_enterprise_1', now),
    )

    log_audit(conn, user['id'], user['name'], 'USER_INVITE', f"Invited {name} ({email}) as {role}")
    create_notification(conn, 'all', user['id'], 'New Colleague Joined', f"{name} was added to the workspace team.", 'info')
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "id": user_id, "name": name, "email": email, "role": role}), 201


@users_teams_bp.get('/api/workspace')
def get_workspace():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM workspaces WHERE id = ?', ('ws_enterprise_1',))
    ws = cur.fetchone()
    conn.close()
    if ws:
        return jsonify(dict(ws))
    return jsonify({"id": "ws_enterprise_1", "name": "Nexa Enterprise Workspace", "tier": "Pro"})
