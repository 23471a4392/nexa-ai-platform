"""Authentication and session management routes."""
from __future__ import annotations

import os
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

DEMO_ROLE_EMAILS = {
    'admin': 'admin@nexa.ai',
    'engineer': 'engineer@nexa.ai',
    'knowledge_manager': 'knowledge@nexa.ai',
    'operator': 'operator@nexa.ai',
    'member': 'member@nexa.ai',
}


def _serialize_user(user) -> dict:
    """Extract safe public user profile fields without credentials."""
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "role_title": user["role_title"],
        "initials": user["initials"],
        "avatar_photo": user["avatar_photo"],
    }


def _issue_auth_session_response(user_profile: dict, *, status_code: int = 200):
    """Mint a persistent HMAC session token and return the standard auth envelope."""
    session_info = issue_session_token(
        user_profile["id"],
        ip_address=request.remote_addr or '',
        user_agent=request.headers.get('User-Agent', ''),
    )
    token = session_info['token']
    SESSIONS[token] = user_profile["id"]
    return jsonify({
        "status": "success",
        "token": token,
        "expires_at": session_info['expires_at'],
        "user": user_profile,
    }), status_code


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

    user_profile = {
        "id": user_id,
        "email": email,
        "name": name,
        "role": role,
        "role_title": role_title,
        "initials": initials,
        "avatar_photo": photo,
    }
    return _issue_auth_session_response(user_profile, status_code=201)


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
    user_profile = _serialize_user(user)
    conn.close()
    return _issue_auth_session_response(user_profile, status_code=200)


@auth_bp.post('/api/auth/demo-login')
def auth_demo_login():
    """Issue a sandboxed demo session for a built-in persona when demo auth is enabled."""
    env_mode = os.environ.get('NEXA_ENV', 'development').strip().lower()
    demo_override = os.environ.get('NEXA_ENABLE_DEMO_AUTH', '').strip() == '1'
    if env_mode == 'production' and not demo_override:
        return jsonify({"error": "Demo authentication is disabled in production"}), 403

    data = request.get_json(silent=True) or {}
    role = (data.get('role') or '').strip().lower()
    email = DEMO_ROLE_EMAILS.get(role)
    if not email:
        return jsonify({"error": "Unsupported demo role requested"}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cur.fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "Demo account not initialized"}), 404
    if 'is_active' in user.keys() and user['is_active'] == 0:
        conn.close()
        return jsonify({"error": "Account has been deactivated"}), 403

    user_profile = _serialize_user(user)
    log_audit(conn, user['id'], user['name'], 'USER_DEMO_LOGIN', f"Demo role switch to {role}")
    conn.commit()
    conn.close()
    return _issue_auth_session_response(user_profile, status_code=200)


@auth_bp.get('/api/auth/me')
def auth_me():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"user": _serialize_user(user)})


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
