"""Authentication and session management routes."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request

from core_helpers import SESSIONS, create_notification, get_current_user, log_audit
from db import get_db, hash_password, needs_rehash, verify_password
from services.token_service import (
    issue_session_token,
    list_user_sessions,
    revoke_all_user_sessions,
    revoke_session_token,
)
from utils.validators import validate_email, validate_enum, validate_non_empty_str, validate_password_strength

auth_bp = Blueprint("auth_bp", __name__)


@auth_bp.post('/api/auth/register')
def auth_register():
    data = request.get_json(silent=True) or {}
    email_raw = (data.get('email') or '').strip().lower()
    password_raw = (data.get('password') or '').strip()
    name_raw = (data.get('name') or '').strip()
    if not email_raw or not password_raw or not name_raw:
        return jsonify({"error": "Name, email, and password are required"}), 400

    email = validate_email(email_raw)
    password = validate_password_strength(password_raw)
    name = validate_non_empty_str(name_raw, 'name', max_length=120)
    role = validate_enum(
        data.get('role', 'member'),
        ('admin', 'engineer', 'knowledge_manager', 'operator', 'member'),
        'role',
        default='member',
    )

    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id FROM users WHERE email = ?', (email,))
    if cur.fetchone():
        conn.close()
        return jsonify({"error": "An account with this email already exists"}), 409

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
    photo = 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80'

    cur.execute(
        '''
        INSERT INTO users (id, email, password_hash, name, role, role_title, initials, avatar_photo, workspace_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''',
        (user_id, email, hash_password(password), name, role, role_title, initials, photo, 'ws_enterprise_1', now),
    )

    log_audit(conn, user_id, name, 'USER_REGISTER', f"User registered as {role}")
    create_notification(conn, 'u_admin', user_id, 'New User Registered', f"{name} ({email}) joined as {role_title}", 'info')
    conn.commit()
    conn.close()

    session_info = issue_session_token(
        user_id,
        ip_address=request.remote_addr or '',
        user_agent=request.headers.get('User-Agent', ''),
    )
    token = session_info['token']
    SESSIONS[token] = user_id

    return jsonify({
        "status": "success",
        "token": token,
        "expires_at": session_info['expires_at'],
        "user": {
            "id": user_id,
            "email": email,
            "name": name,
            "role": role,
            "role_title": role_title,
            "initials": initials,
            "avatar_photo": photo,
        },
    }), 201


@auth_bp.post('/api/auth/login')
def auth_login():
    data = request.get_json(silent=True) or {}
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cur.fetchone()

    if not user or not verify_password(password, user['password_hash']):
        conn.close()
        return jsonify({"error": "Invalid email or password credentials"}), 401

    if 'is_active' in user.keys() and user['is_active'] == 0:
        conn.close()
        return jsonify({"error": "Account has been deactivated"}), 403

    if needs_rehash(user['password_hash']):
        cur.execute('UPDATE users SET password_hash = ? WHERE id = ?', (hash_password(password), user['id']))
        conn.commit()
    conn.close()

    session_info = issue_session_token(
        user['id'],
        ip_address=request.remote_addr or '',
        user_agent=request.headers.get('User-Agent', ''),
    )
    token = session_info['token']
    SESSIONS[token] = user['id']

    return jsonify({
        "status": "success",
        "token": token,
        "expires_at": session_info['expires_at'],
        "user": {
            "id": user['id'],
            "email": user['email'],
            "name": user['name'],
            "role": user['role'],
            "role_title": user['role_title'],
            "initials": user['initials'],
            "avatar_photo": user['avatar_photo'],
        },
    })


@auth_bp.get('/api/auth/me')
def auth_me():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({
        "user": {
            "id": user['id'],
            "email": user['email'],
            "name": user['name'],
            "role": user['role'],
            "role_title": user['role_title'],
            "initials": user['initials'],
            "avatar_photo": user['avatar_photo'],
        }
    })


@auth_bp.post('/api/auth/logout')
def auth_logout():
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        token = auth_header[7:].strip()
        SESSIONS.pop(token, None)
        revoke_session_token(token)
    return jsonify({"status": "logged_out"})


@auth_bp.get('/api/auth/sessions')
def auth_sessions():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"sessions": list_user_sessions(user['id'])})


@auth_bp.post('/api/auth/revoke-all')
def auth_revoke_all():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    revoked_count = revoke_all_user_sessions(user['id'])
    return jsonify({"status": "success", "revoked_count": revoked_count})
