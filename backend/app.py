"""
NexaAI Enterprise Platform - Full-Stack REST API & Real-time Server
Flask backend with SQLite database, role-based access control, work assignments, and SSE live streams.
"""
import os
import sys
import json
import uuid
import queue
import threading
from datetime import datetime, timezone
from flask import Flask, abort, jsonify, request, send_from_directory, Response
from flask_cors import CORS

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(__file__))

from db import get_db, init_db, hash_password, verify_password, needs_rehash
from diagnostics import get_system_diagnostics
from migrations import get_migration_status, run_migrations
from middleware.request_id import register_request_id_middleware
from middleware.errors import register_error_handlers
from middleware.rate_limit import register_rate_limit_middleware, rate_limiter
from middleware.security_headers import register_security_headers_middleware
from utils.validators import (
    sanitize_text,
    validate_email,
    validate_enum,
    validate_non_empty_str,
    validate_password_strength,
)
from services.token_service import (
    issue_session_token,
    validate_session_token,
    revoke_session_token,
    revoke_all_user_sessions,
    list_user_sessions,
)
from services.apikey_service import (
    create_api_key_record,
    generate_api_key,
    verify_api_key,
)
from services.rbac_service import (
    enforce_permission,
    get_rbac_matrix,
    get_role_permissions,
)
from services.chunker import persist_document_chunks
from services.embedder import embed_document_chunks, embed_text
from services.retriever import hybrid_search
from services.doc_inspector import get_document_chunks, get_document_detail, summarize_document
from services.doc_metadata import normalize_tags, update_document_revision, update_document_tags
from services.doc_parser import format_size_bytes, parse_document_bytes
from services.export_service import export_documents
from services.pii_redactor import detect_and_redact_pii
from services.guardrail_engine import evaluate_guardrails
from services.knowledge_graph import build_knowledge_graph
from services.query_cache import rag_query_cache
from services.rag_chat import build_rag_grounded_reply
from services.agent_runner import execute_agent_task, list_agent_runs
from services.agent_manager import clone_agent, get_agent_by_id, update_agent_config
from services.tool_runtime import execute_tool, list_available_tools
from services.workflow_engine import (
    create_workflow,
    execute_workflow,
    get_workflow,
    list_workflow_runs,
    list_workflows,
)
from services.prompt_engine import render_prompt_template, render_saved_prompt
from services.prompt_versions import diff_prompt_versions, list_prompt_versions, record_prompt_version
from services.eval_engine import list_evaluations, run_evaluation_suite
from services.model_registry import estimate_inference_cost, get_model, list_models
from services.inference_router import run_completion
from services.chat_manager import export_chat_transcript, search_chat_messages, update_chat_metadata
from services.feedback_service import get_feedback_summary, submit_message_feedback
from services.webhook_service import (
    delete_webhook,
    dispatch_webhook_event,
    list_webhook_deliveries,
    list_webhooks,
    register_webhook,
)
from services.job_scheduler import (
    create_scheduled_job,
    delete_scheduled_job,
    list_scheduled_jobs,
    toggle_scheduled_job,
    trigger_scheduled_job,
)
from services.marketplace_service import (
    install_plugin,
    list_marketplace_plugins,
    toggle_plugin,
    uninstall_plugin,
)
from services.quota_service import check_resource_quota, check_token_quota, get_quota_status
from services.billing_service import calculate_metered_bill, export_invoices_csv, generate_invoice
from services.analytics_service import get_model_usage_breakdown, get_timeseries_analytics
from services.audit_service import export_audit_logs, query_audit_logs
from services.team_service import deactivate_member, get_safe_user, update_member_role, update_own_profile
from services.task_service import add_task_comment, get_task_detail, list_task_comments, update_task_fields
from services.notification_service import clear_user_notifications, delete_notification, get_unread_count
from services.feature_flags_service import evaluate_flag, list_feature_flags, upsert_feature_flag
from services.settings_service import get_workspace_settings, update_workspace_settings
from services.experiment_service import (
    assign_experiment_variant,
    create_experiment,
    list_experiments,
    record_experiment_conversion,
)
from services.backup_service import create_workspace_snapshot, verify_snapshot_checksum
from services.metrics_service import metrics_collector, register_metrics_middleware, render_prometheus_text
from services.contact_service import list_contact_inquiries, submit_contact_inquiry, update_inquiry_status
from services.global_search import unified_search

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app)
register_request_id_middleware(app)
register_rate_limit_middleware(app)
register_security_headers_middleware(app)
register_metrics_middleware(app)
register_error_handlers(app)

# In-memory simple token map for active sessions: { token: user_id }
SESSIONS = {}

# Server-Sent Events (SSE) notification broker
# Map of user_id -> list of queues
SSE_SUBSCRIBERS = {}
SSE_LOCK = threading.Lock()

def broadcast_event(event_type: str, data: dict, recipient_id: str = None):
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
        # If an explicit invalid Bearer token was presented, do not fall back to default admin
        if token:
            return None
        # Fallback: if no token provided, look up header X-User-Id or return default admin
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
    notif_id = f"notif_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO notifications (id, workspace_id, recipient_id, sender_id, title, message, notif_type, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
    ''', (notif_id, 'ws_enterprise_1', recipient_id, sender_id, title, message, notif_type, now))
    
    # Broadcast in real time
    broadcast_event('notification', {
        'id': notif_id,
        'title': title,
        'message': message,
        'notif_type': notif_type,
        'recipient_id': recipient_id,
        'time': 'Just now'
    }, recipient_id=recipient_id)

def log_audit(conn, user_id, user_name, action, details):
    audit_id = f"audit_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO audit_logs (id, workspace_id, user_id, user_name, action, details, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (audit_id, 'ws_enterprise_1', user_id, user_name, action, details, now))

# =========================================================================
# STATIC ROUTES
# =========================================================================
@app.route('/')
def serve_index():
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    if path == 'api' or path.startswith('api/'):
        abort(404)
    return send_from_directory(FRONTEND_DIR, path)

# =========================================================================
# AUTHENTICATION ENDPOINTS
# =========================================================================
@app.post('/api/auth/register')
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
        'member': 'Enterprise Solutions Analyst'
    }
    role_title = role_titles.get(role, 'Enterprise Member')

    # Stock authentic photo placeholder
    photo = 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80'

    cur.execute('''
        INSERT INTO users (id, email, password_hash, name, role, role_title, initials, avatar_photo, workspace_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, email, hash_password(password), name, role, role_title, initials, photo, 'ws_enterprise_1', now))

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
            "avatar_photo": photo
        }
    }), 201

@app.post('/api/auth/login')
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
            "avatar_photo": user['avatar_photo']
        }
    })

@app.get('/api/auth/me')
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
            "avatar_photo": user['avatar_photo']
        }
    })

@app.post('/api/auth/logout')
def auth_logout():
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        token = auth_header[7:].strip()
        SESSIONS.pop(token, None)
        revoke_session_token(token)
    return jsonify({"status": "logged_out"})


@app.get('/api/auth/sessions')
def auth_sessions():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"sessions": list_user_sessions(user['id'])})


@app.post('/api/auth/revoke-all')
def auth_revoke_all():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    revoked_count = revoke_all_user_sessions(user['id'])
    return jsonify({"status": "success", "revoked_count": revoked_count})

# =========================================================================
# USERS & TEAM ENDPOINTS
# =========================================================================
@app.get('/api/users')
def list_users():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, email, name, role, role_title, initials, avatar_photo, COALESCE(is_active, 1) as is_active, created_at FROM users')
    users = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(users)


@app.get('/api/users/<user_id>')
def get_user_endpoint(user_id):
    u = get_safe_user(user_id)
    if not u:
        return jsonify({"error": "User not found"}), 404
    return jsonify(u)


@app.patch('/api/users/<user_id>/role')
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


@app.post('/api/users/<user_id>/deactivate')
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


@app.put('/api/users/me/profile')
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

@app.post('/api/users/invite')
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
        'member': 'Enterprise Solutions Analyst'
    }
    role_title = role_titles.get(role, 'Enterprise Member')
    default_pwd = 'password123'
    photo = 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80'

    cur.execute('''
        INSERT INTO users (id, email, password_hash, name, role, role_title, initials, avatar_photo, workspace_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, email, hash_password(default_pwd), name, role, role_title, initials, photo, 'ws_enterprise_1', now))

    log_audit(conn, user['id'], user['name'], 'USER_INVITE', f"Invited {name} ({email}) as {role}")
    create_notification(conn, 'all', user['id'], 'New Colleague Joined', f"{name} was added to the workspace team.", 'info')
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "id": user_id, "name": name, "email": email, "role": role}), 201

# =========================================================================
# WORKSPACE & DASHBOARD TELEMETRY
# =========================================================================
@app.get('/api/workspace')
def get_workspace():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM workspaces WHERE id = ?', ('ws_enterprise_1',))
    ws = cur.fetchone()
    conn.close()
    if ws:
        return jsonify(dict(ws))
    return jsonify({"id": "ws_enterprise_1", "name": "Nexa Enterprise Workspace", "tier": "Pro"})

@app.get('/api/dashboard')
def get_dashboard():
    user = get_current_user() or {'id': 'u_admin', 'role': 'admin', 'name': 'Nagaphani Sree'}
    conn = get_db()
    cur = conn.cursor()

    cur.execute('SELECT COUNT(*) FROM documents')
    doc_count = cur.fetchone()[0]

    cur.execute('SELECT COUNT(*) FROM agents WHERE status = "Active"')
    active_agents = cur.fetchone()[0]

    cur.execute('SELECT COUNT(*) FROM tasks WHERE status != "Completed"')
    pending_tasks = cur.fetchone()[0]

    cur.execute('SELECT COUNT(*) FROM tasks WHERE assigned_to_user_id = ?', (user['id'],))
    my_tasks = cur.fetchone()[0]

    cur.execute('SELECT * FROM workspaces WHERE id = "ws_enterprise_1"')
    ws = dict(cur.fetchone())

    conn.close()

    return jsonify({
        "workspace": ws,
        "metrics": {
            "total_documents": doc_count,
            "active_agents": active_agents,
            "pending_tasks": pending_tasks,
            "my_tasks": my_tasks,
            "tokens_used": ws.get('tokens_used', 184320),
            "requests_count": ws.get('requests_count', 4821),
            "active_users": ws.get('active_users', 1284)
        },
        "user_role": user['role']
    })

@app.get('/api/analytics/timeseries')
def analytics_timeseries_endpoint():
    tf = request.args.get('timeframe', '30d')
    return jsonify(get_timeseries_analytics(timeframe=tf))


@app.get('/api/analytics/models')
def analytics_models_endpoint():
    return jsonify(get_model_usage_breakdown())


@app.get('/api/audit-logs')
def get_audit_logs():
    action = request.args.get('action')
    user_id = request.args.get('user_id')
    search = request.args.get('search')
    limit = int(request.args.get('limit', 25))
    offset = int(request.args.get('offset', 0))
    return jsonify(query_audit_logs(action=action, user_id=user_id, search=search, limit=limit, offset=offset)['logs'])


@app.get('/api/audit-logs/query')
def query_audit_logs_endpoint():
    return jsonify(query_audit_logs(
        action=request.args.get('action'),
        user_id=request.args.get('user_id'),
        search=request.args.get('search'),
        limit=int(request.args.get('limit', 25)),
        offset=int(request.args.get('offset', 0)),
    ))


@app.get('/api/audit-logs/export')
def export_audit_logs_endpoint():
    fmt = request.args.get('format', 'csv')
    action = request.args.get('action')
    try:
        payload, mimetype, filename = export_audit_logs(fmt=fmt, action=action)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    return Response(
        payload,
        mimetype=mimetype,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

# =========================================================================
# DOCUMENTS (RAG KNOWLEDGE BASE) ENDPOINTS
# =========================================================================
@app.get('/api/documents')
def list_documents():
    search = request.args.get('search', '').strip().lower()
    doc_type = request.args.get('type', 'all').strip().lower()
    tag_filter = request.args.get('tag', '').strip().lower()

    conn = get_db()
    cur = conn.cursor()
    query = 'SELECT * FROM documents WHERE 1=1'
    params = []

    if doc_type != 'all':
        query += ' AND LOWER(doc_type) = ?'
        params.append(doc_type)
    if search:
        query += ' AND (LOWER(name) LIKE ? OR LOWER(content) LIKE ?)'
        params.extend([f"%{search}%", f"%{search}%"])

    query += ' ORDER BY created_at DESC'
    cur.execute(query, params)
    docs = []
    for r in cur.fetchall():
        d = dict(r)
        tags = json.loads(d.get('tags_json') or '[]')
        d['tags'] = tags
        d['version'] = d.get('version') or 1
        if tag_filter and tag_filter not in [t.lower() for t in tags]:
            continue
        docs.append(d)
    conn.close()
    return jsonify(docs)

@app.post('/api/documents/upload')
def upload_document():
    """Ingest a multipart file or raw text payload with automatic format parsing and indexing."""
    user = get_current_user() or {'id': 'u_km', 'name': 'Knowledge Specialist'}
    if 'file' in request.files:
        uploaded = request.files['file']
        filename = sanitize_text(uploaded.filename or 'Uploaded_Document.txt', max_length=180) or 'Uploaded_Document.txt'
        raw_bytes = uploaded.read()
        content, doc_type = parse_document_bytes(raw_bytes, filename)
        size_bytes = format_size_bytes(len(raw_bytes))
    else:
        data = request.get_json(silent=True) or {}
        filename = sanitize_text(data.get('name', 'Uploaded_Document.txt'), max_length=180) or 'Uploaded_Document.txt'
        raw_content = str(data.get('content', ''))
        content, doc_type = parse_document_bytes(raw_content.encode('utf-8'), filename)
        size_bytes = format_size_bytes(len(raw_content.encode('utf-8')))

    if not content.strip():
        return jsonify({"error": "Uploaded document contains no extractable text"}), 400

    doc_id = f"doc_{uuid.uuid4().hex[:8]}"
    vectors_count = int(len(content) * 1.8) + 120
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO documents (id, workspace_id, user_id, name, doc_type, size_bytes, vectors_count, chunks_count, status, content, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (doc_id, 'ws_enterprise_1', user['id'], filename, doc_type, size_bytes, vectors_count, 0, 'Indexed', content, now))
    conn.commit()
    conn.close()

    persisted_chunks = persist_document_chunks(doc_id, content)
    embed_document_chunks(doc_id)
    chunks_count = len(persisted_chunks)

    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE documents SET chunks_count = ? WHERE id = ?', (chunks_count, doc_id))
    log_audit(conn, user['id'], user['name'], 'DOCUMENT_UPLOAD', f"Parsed and indexed {filename} ({doc_type}, {chunks_count} chunks)")
    conn.commit()
    conn.close()
    rag_query_cache.invalidate_all()

    return jsonify({
        "status": "success",
        "id": doc_id,
        "name": filename,
        "doc_type": doc_type,
        "size_bytes": size_bytes,
        "vectors_count": vectors_count,
        "chunks_count": chunks_count,
    }), 201


@app.post('/api/documents')
def create_document():
    user = get_current_user() or {'id': 'u_km', 'name': 'Knowledge Specialist'}
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip() or 'Untitled_Document.pdf'
    doc_type = data.get('type', 'PDF').strip()
    content = data.get('content', '').strip() or 'Indexed knowledge content.'
    size_bytes = data.get('size', '1.5 MB')
    tags = normalize_tags(data.get('tags', []))
    pii_redactions = 0
    if data.get('redact_pii'):
        redaction = detect_and_redact_pii(content)
        content = redaction['redacted_text']
        pii_redactions = redaction['redaction_count']

    doc_id = f"doc_{uuid.uuid4().hex[:8]}"
    vectors_count = int(len(content) * 1.8) + 120
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO documents (id, workspace_id, user_id, name, doc_type, size_bytes, vectors_count, chunks_count, status, content, tags_json, version, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
    ''', (doc_id, 'ws_enterprise_1', user['id'], name, doc_type, size_bytes, vectors_count, 0, 'Indexed', content, json.dumps(tags), now))
    conn.commit()
    conn.close()

    persisted_chunks = persist_document_chunks(doc_id, content)
    embed_document_chunks(doc_id)
    chunks_count = len(persisted_chunks)

    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE documents SET chunks_count = ? WHERE id = ?', (chunks_count, doc_id))
    log_audit(conn, user['id'], user['name'], 'DOCUMENT_INDEX', f"Uploaded and indexed {name} ({vectors_count} vectors, {chunks_count} chunks)")
    create_notification(conn, 'all', user['id'], 'Document Ingested', f"{name} is indexed and accessible for RAG.", 'success')
    conn.commit()
    conn.close()
    rag_query_cache.invalidate_all()

    return jsonify({
        "status": "success",
        "id": doc_id,
        "name": name,
        "doc_type": doc_type,
        "vectors_count": vectors_count,
        "chunks_count": chunks_count,
        "pii_redactions": pii_redactions,
    }), 201


@app.get('/api/knowledge/graph')
def knowledge_graph_endpoint():
    """Return document-entity knowledge graph nodes and relationship edges."""
    limit_docs = max(1, min(200, int(request.args.get('limit', 50))))
    return jsonify(build_knowledge_graph(limit_docs=limit_docs))


@app.post('/api/guardrails/check')
def check_guardrails_endpoint():
    """Run prompt-injection and safety policy checks on candidate text."""
    data = request.get_json(silent=True) or {}
    text = str(data.get('text', ''))
    threshold = float(data.get('threshold', 0.8))
    return jsonify(evaluate_guardrails(text, block_threshold=threshold))


@app.post('/api/documents/redact')
def redact_document_preview():
    """Scan and redact PII from arbitrary document text before indexing."""
    data = request.get_json(silent=True) or {}
    text = str(data.get('text', ''))
    return jsonify(detect_and_redact_pii(text))

@app.post('/api/documents/<doc_id>/reindex')
def reindex_document(doc_id):
    user = get_current_user() or {'id': 'u_km', 'name': 'Knowledge Specialist'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM documents WHERE id = ?', (doc_id,))
    doc = cur.fetchone()
    if not doc:
        conn.close()
        return jsonify({"error": "Document not found"}), 404

    new_vectors = int(doc['vectors_count'] * 1.05) + 10
    now = datetime.now(timezone.utc).isoformat()
    conn.close()
    persisted_chunks = persist_document_chunks(doc_id, doc['content'] or '')
    embed_document_chunks(doc_id)

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'UPDATE documents SET vectors_count = ?, chunks_count = ?, created_at = ? WHERE id = ?',
        (new_vectors, len(persisted_chunks), now, doc_id),
    )
    log_audit(conn, user['id'], user['name'], 'DOCUMENT_REINDEX', f"Re-indexed {doc['name']} ({new_vectors} vectors)")
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "vectors_count": new_vectors, "chunks_count": len(persisted_chunks)})

@app.route('/api/documents/search', methods=['GET', 'POST'])
def search_documents():
    """Execute hybrid BM25 + vector semantic search across indexed documents."""
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        query = str(data.get('query', data.get('q', ''))).strip()
        top_k = int(data.get('top_k', 5))
        doc_type = data.get('type')
        alpha = float(data.get('alpha', 0.6))
    else:
        query = request.args.get('q', '').strip()
        top_k = int(request.args.get('top_k', 5))
        doc_type = request.args.get('type')
        alpha = float(request.args.get('alpha', 0.6))

    if not query:
        return jsonify({"error": "Search query 'q' is required"}), 400

    cache_key = f"{query.lower()}|{top_k}|{(doc_type or 'all').lower()}|{round(alpha, 2)}"
    cached = rag_query_cache.get(cache_key)
    if cached is not None:
        return jsonify({
            "query": query,
            "count": len(cached),
            "cached": True,
            "results": cached,
        })

    results = hybrid_search(query=query, top_k=top_k, doc_type=doc_type, alpha=alpha)
    rag_query_cache.set(cache_key, results)
    return jsonify({
        "query": query,
        "count": len(results),
        "cached": False,
        "results": results,
    })


@app.get('/api/cache/stats')
def cache_stats_endpoint():
    """Return RAG query cache utilization and hit-rate metrics."""
    return jsonify(rag_query_cache.stats())


@app.post('/api/cache/clear')
def cache_clear_endpoint():
    """Clear all cached RAG search responses."""
    cleared = rag_query_cache.invalidate_all()
    return jsonify({"status": "success", "cleared_entries": cleared})


@app.post('/api/embeddings')
def create_embeddings():
    """Generate dense vector embeddings for one or more input texts."""
    data = request.get_json(silent=True) or {}
    raw_input = data.get('input', '')
    dims = int(data.get('dims', 128))
    if dims < 16 or dims > 1536:
        return jsonify({"error": "dims must be between 16 and 1536"}), 422
    texts = raw_input if isinstance(raw_input, list) else [str(raw_input)]
    vectors = [{"index": idx, "embedding": embed_text(str(t), dims=dims)} for idx, t in enumerate(texts)]
    return jsonify({"model": "nexa-embed-v1", "dims": dims, "data": vectors})


@app.get('/api/documents/export')
def export_documents_endpoint():
    """Export indexed knowledge base catalog in JSON or CSV format."""
    fmt = request.args.get('format', 'json')
    doc_type = request.args.get('type')
    try:
        payload, mimetype, filename = export_documents(fmt=fmt, doc_type=doc_type)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    return Response(
        payload,
        mimetype=mimetype,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get('/api/documents/<doc_id>')
def get_document_by_id(doc_id):
    doc = get_document_detail(doc_id)
    if not doc:
        return jsonify({"error": "Document not found"}), 404
    return jsonify(doc)


@app.get('/api/documents/<doc_id>/chunks')
def list_document_chunks(doc_id):
    include_vectors = request.args.get('include_vectors', 'false').lower() in ('1', 'true', 'yes')
    chunks = get_document_chunks(doc_id, include_vectors=include_vectors)
    if chunks is None:
        return jsonify({"error": "Document not found"}), 404
    return jsonify({"document_id": doc_id, "count": len(chunks), "chunks": chunks})


@app.get('/api/documents/<doc_id>/summary')
def document_summary(doc_id):
    max_sentences = int(request.args.get('sentences', 3))
    summary = summarize_document(doc_id, max_sentences=max(1, min(10, max_sentences)))
    if not summary:
        return jsonify({"error": "Document not found"}), 404
    return jsonify(summary)


@app.put('/api/documents/<doc_id>/tags')
def set_document_tags(doc_id):
    data = request.get_json(silent=True) or {}
    tags = data.get('tags', [])
    updated = update_document_tags(doc_id, tags)
    if updated is None:
        return jsonify({"error": "Document not found"}), 404
    return jsonify({"status": "success", "document_id": doc_id, "tags": updated})


@app.patch('/api/documents/<doc_id>')
def patch_document(doc_id):
    data = request.get_json(silent=True) or {}
    updated = update_document_revision(
        doc_id,
        name=data.get('name'),
        content=data.get('content'),
        tags=data.get('tags'),
    )
    if not updated:
        return jsonify({"error": "Document not found"}), 404
    rag_query_cache.invalidate_all()
    return jsonify({"status": "success", **updated})


@app.delete('/api/documents/<doc_id>')
def delete_document(doc_id):
    user = get_current_user() or {'id': 'u_km', 'name': 'Knowledge Specialist', 'role': 'knowledge_manager'}
    enforce_permission(user, 'documents:delete')
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT name FROM documents WHERE id = ?', (doc_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Document not found"}), 404

    name = row['name']
    cur.execute('DELETE FROM documents WHERE id = ?', (doc_id,))
    log_audit(conn, user['id'], user['name'], 'DOCUMENT_DELETE', f"Deleted document {name}")
    conn.commit()
    conn.close()
    rag_query_cache.invalidate_all()
    return jsonify({"status": "success", "deleted": doc_id})

# =========================================================================
# AUTONOMOUS AI AGENTS ENDPOINTS
# =========================================================================
@app.get('/api/workflows')
def list_workflows_endpoint():
    return jsonify(list_workflows())


@app.post('/api/workflows')
def create_workflow_endpoint():
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    try:
        wf = create_workflow(
            name=data.get('name', 'Untitled Workflow'),
            description=data.get('description', ''),
            nodes=data.get('nodes', []),
            user_id=user['id'],
        )
        return jsonify({"status": "success", "workflow": wf}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422


@app.get('/api/workflows/<workflow_id>')
def get_workflow_endpoint(workflow_id):
    wf = get_workflow(workflow_id)
    if not wf:
        return jsonify({"error": "Workflow not found"}), 404
    return jsonify(wf)


@app.post('/api/workflows/<workflow_id>/run')
def run_workflow_endpoint(workflow_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    input_text = sanitize_text(data.get('input', 'Analyze workspace compliance'), max_length=1000) or 'Analyze workspace compliance'
    result = execute_workflow(workflow_id, input_text, user['id'], user.get('name', 'Engineer'))
    if not result:
        return jsonify({"error": "Workflow not found"}), 404
    return jsonify(result)


@app.get('/api/workflows/<workflow_id>/runs')
def list_workflow_runs_endpoint(workflow_id):
    runs = list_workflow_runs(workflow_id)
    if runs is None:
        return jsonify({"error": "Workflow not found"}), 404
    return jsonify({"workflow_id": workflow_id, "count": len(runs), "runs": runs})


@app.get('/api/tools')
def get_tools_endpoint():
    """List all registered autonomous agent tools and aliases."""
    return jsonify({"tools": list_available_tools()})


@app.post('/api/tools/execute')
def execute_tool_endpoint():
    """Execute a sandboxed agent tool by name or alias."""
    data = request.get_json(silent=True) or {}
    tool_name = str(data.get('tool', '')).strip()
    args = data.get('args') or {}
    if not tool_name:
        return jsonify({"error": "Tool name is required"}), 400
    try:
        result = execute_tool(tool_name, args)
        return jsonify(result)
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, json.JSONDecodeError, ZeroDivisionError) as exc:
        return jsonify({"error": f"Tool execution error: {exc}"}), 422


@app.get('/api/agents')
def list_agents():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM agents ORDER BY created_at DESC')
    agents = []
    for r in cur.fetchall():
        d = dict(r)
        d['tools'] = json.loads(d.get('tools_json') or '[]')
        agents.append(d)
    conn.close()
    return jsonify(agents)

@app.post('/api/agents')
def create_agent():
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip() or 'Untitled Agent'
    role = data.get('role', 'Operations').strip()
    model = data.get('model', 'Nexa Reasoner Pro').strip()
    prompt = data.get('system_prompt', 'Execute automated workflows.').strip()
    tools = data.get('tools', ['Document Retrieval'])

    agent_id = f"agent_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO agents (id, workspace_id, user_id, name, role, model, status, executions_count, schedule, system_prompt, tools_json, last_run, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (agent_id, 'ws_enterprise_1', user['id'], name, role, model, 'Active', 0, 'On-Demand', prompt, json.dumps(tools), 'Just now', now))

    log_audit(conn, user['id'], user['name'], 'AGENT_DEPLOY', f"Deployed agent {name} ({model})")
    create_notification(conn, 'all', user['id'], 'New Agent Deployed', f"{name} is active with {len(tools)} tools.", 'info')
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "id": agent_id, "name": name}), 201

@app.get('/api/agents/<agent_id>')
def get_agent_detail_endpoint(agent_id):
    agent = get_agent_by_id(agent_id)
    if not agent:
        return jsonify({"error": "Agent not found"}), 404
    return jsonify(agent)


@app.route('/api/agents/<agent_id>', methods=['PUT', 'PATCH'])
def update_agent_endpoint(agent_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    updated = update_agent_config(agent_id, data)
    if not updated:
        return jsonify({"error": "Agent not found"}), 404
    conn = get_db()
    log_audit(conn, user['id'], user.get('name', 'Engineer'), 'AGENT_UPDATE', f"Updated agent {updated['name']}")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "agent": updated})


@app.post('/api/agents/<agent_id>/clone')
def clone_agent_endpoint(agent_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    cloned = clone_agent(agent_id, user['id'], new_name=data.get('name'))
    if not cloned:
        return jsonify({"error": "Agent not found"}), 404
    conn = get_db()
    log_audit(conn, user['id'], user.get('name', 'Engineer'), 'AGENT_CLONE', f"Cloned agent {agent_id} as {cloned['name']}")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "agent": cloned}), 201


@app.post('/api/agents/<agent_id>/toggle')
def toggle_agent(agent_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT status, name FROM agents WHERE id = ?', (agent_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Agent not found"}), 404

    new_status = 'Paused' if row['status'] == 'Active' else 'Active'
    cur.execute('UPDATE agents SET status = ? WHERE id = ?', (new_status, agent_id))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "agent_status": new_status})

@app.post('/api/agents/<agent_id>/run')
def run_agent(agent_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    task_input = sanitize_text(data.get('task', 'Default execution task'), max_length=1000) or 'Default execution task'

    outcome = execute_agent_task(agent_id, user['id'], user.get('name', 'Engineer'), task_input)
    if outcome.get("not_found"):
        return jsonify({"error": "Agent not found"}), 404
    if outcome.get("paused"):
        return jsonify({"error": f"Agent '{outcome['agent']}' is paused and cannot run"}), 409
    if outcome.get("blocked"):
        return jsonify({"error": "Agent task blocked by guardrails", "guardrail": outcome["guardrail"]}), 400

    conn = get_db()
    log_audit(conn, user['id'], user.get('name', 'Engineer'), 'AGENT_EXECUTE', f"Executed agent {outcome['agent']}: {task_input}")
    conn.commit()
    conn.close()

    return jsonify(outcome)


@app.get('/api/agents/<agent_id>/runs')
def get_agent_runs_endpoint(agent_id):
    limit = int(request.args.get('limit', 20))
    runs = list_agent_runs(agent_id, limit=limit)
    if runs is None:
        return jsonify({"error": "Agent not found"}), 404
    return jsonify({"agent_id": agent_id, "count": len(runs), "runs": runs})

@app.delete('/api/agents/<agent_id>')
def delete_agent(agent_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM agents WHERE id = ?', (agent_id,))
    log_audit(conn, user['id'], user['name'], 'AGENT_DELETE', f"Decommissioned agent {agent_id}")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": agent_id})

# =========================================================================
# PROMPTS LIBRARY & EVALUATION BENCHMARK
# =========================================================================
@app.get('/api/prompts')
def list_prompts():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM prompts ORDER BY created_at DESC')
    prompts = []
    for r in cur.fetchall():
        d = dict(r)
        d['variables'] = json.loads(d.get('variables_json') or '[]')
        prompts.append(d)
    conn.close()
    return jsonify(prompts)

@app.post('/api/prompts')
def create_prompt():
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    title = data.get('title', '').strip() or 'Untitled Prompt'
    category = data.get('category', 'General').strip()
    template = data.get('template', '').strip() or 'Prompt template content.'

    import re
    variables = re.findall(r'\{\{([a-zA-Z0-9_]+)\}\}', template)
    prompt_id = f"prompt_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO prompts (id, workspace_id, user_id, title, category, template, variables_json, uses_count, author_name, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
    ''', (prompt_id, 'ws_enterprise_1', user['id'], title, category, template, json.dumps(variables), user['name'], now))
    conn.commit()
    conn.close()
    record_prompt_version(prompt_id, template, user['name'], commit_note='Initial version', update_main_prompt=False)

    return jsonify({"status": "success", "id": prompt_id, "title": title, "variables": variables}), 201


@app.put('/api/prompts/<prompt_id>')
def update_prompt_endpoint(prompt_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    template = str(data.get('template', '')).strip()
    if not template:
        return jsonify({"error": "Updated template is required"}), 400
    commit_note = sanitize_text(data.get('commit_note', 'Updated template'), max_length=200) or 'Updated template'
    ver = record_prompt_version(prompt_id, template, user.get('name', 'Engineer'), commit_note=commit_note)
    if not ver:
        return jsonify({"error": "Prompt not found"}), 404
    return jsonify({"status": "success", "version": ver})


@app.get('/api/prompts/<prompt_id>/versions')
def get_prompt_versions_endpoint(prompt_id):
    versions = list_prompt_versions(prompt_id)
    if versions is None:
        return jsonify({"error": "Prompt not found"}), 404
    return jsonify({"prompt_id": prompt_id, "count": len(versions), "versions": versions})


@app.get('/api/prompts/<prompt_id>/diff')
def diff_prompt_versions_endpoint(prompt_id):
    v1 = int(request.args.get('v1', 1))
    v2 = int(request.args.get('v2', 2))
    try:
        diff = diff_prompt_versions(prompt_id, v1, v2)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    if diff is None:
        return jsonify({"error": "Prompt not found"}), 404
    return jsonify(diff)

@app.post('/api/prompts/preview')
def preview_prompt_endpoint():
    """Render an ad-hoc prompt template with provided variables."""
    data = request.get_json(silent=True) or {}
    template = str(data.get('template', ''))
    variables = data.get('variables') or {}
    strict = bool(data.get('strict', True))
    return jsonify(render_prompt_template(template, values=variables, strict=strict))


@app.post('/api/prompts/<prompt_id>/render')
def render_prompt_endpoint(prompt_id):
    """Render a saved prompt template by ID and increment usage count."""
    data = request.get_json(silent=True) or {}
    variables = data.get('variables') or {}
    strict = bool(data.get('strict', True))
    rendered = render_saved_prompt(prompt_id, values=variables, strict=strict)
    if not rendered:
        return jsonify({"error": "Prompt not found"}), 404
    return jsonify(rendered)


@app.post('/api/inference/complete')
def inference_complete_endpoint():
    """Execute a structured chat/RAG completion with model validation and token metering."""
    check_token_quota()
    data = request.get_json(silent=True) or {}
    result = run_completion(
        prompt=str(data.get('prompt', data.get('query', ''))),
        model_name=str(data.get('model', 'Nexa Reasoner Pro')),
        use_rag=bool(data.get('use_rag', True)),
        max_tokens=int(data.get('max_tokens', 1024)),
        temperature=float(data.get('temperature', 0.3)),
    )
    return jsonify(result)


@app.get('/api/models')
def list_models_endpoint():
    """List registered AI models with optional capability filter."""
    cap = request.args.get('capability')
    models = list_models(capability=cap)
    return jsonify({"count": len(models), "models": models})


@app.get('/api/models/<model_id>')
def get_model_endpoint(model_id):
    model = get_model(model_id)
    if not model:
        return jsonify({"error": "Model not found"}), 404
    return jsonify(model)


@app.post('/api/models/estimate-cost')
def estimate_model_cost_endpoint():
    data = request.get_json(silent=True) or {}
    model_id = str(data.get('model', 'Nexa Reasoner Pro'))
    in_tok = int(data.get('input_tokens', 0))
    out_tok = int(data.get('output_tokens', 0))
    return jsonify(estimate_inference_cost(model_id, in_tok, out_tok))


@app.get('/api/evaluations')
def list_evaluations_endpoint():
    limit = int(request.args.get('limit', 20))
    return jsonify(list_evaluations(limit=limit))


@app.post('/api/evaluations')
def run_evaluation_endpoint():
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    try:
        scorecard = run_evaluation_suite(
            cases=data.get('cases', []),
            model=data.get('model', 'Nexa Reasoner Pro'),
            prompt_id=data.get('prompt_id'),
            template=data.get('template'),
            user_id=user['id'],
            pass_threshold=float(data.get('pass_threshold', 0.6)),
        )
        return jsonify({"status": "success", "evaluation": scorecard}), 201
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422


@app.delete('/api/prompts/<prompt_id>')
def delete_prompt(prompt_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM prompts WHERE id = ?', (prompt_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": prompt_id})

# =========================================================================
# DEVELOPER API KEYS ENDPOINTS
# =========================================================================
@app.get('/api/keys')
def list_keys():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, name, prefix, env, scope, expires_at, revoked, last_used, created_at FROM api_keys ORDER BY created_at DESC')
    keys = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(keys)

@app.post('/api/keys')
def create_key():
    user = get_current_user() or {'id': 'u_admin', 'name': 'Nagaphani Sree'}
    data = request.get_json(silent=True) or {}
    name = sanitize_text(data.get('name', ''), max_length=120) or 'Developer Secret Key'
    env = validate_enum(data.get('env', 'Production'), ('Production', 'Staging', 'Development'), 'env', default='Production')
    scope = validate_enum(
        data.get('scope', 'Full Access'),
        ('Full Access', 'Read & Index Only', 'Inference Only', 'Read Only'),
        'scope',
        default='Full Access',
    )
    expires_in_days = data.get('expires_in_days')

    created_key = create_api_key_record(
        user_id=user['id'],
        name=name,
        env=env,
        scope=scope,
        expires_in_days=expires_in_days,
    )

    conn = get_db()
    log_audit(conn, user['id'], user['name'], 'APIKEY_CREATE', f"Generated {env} API Key: {name}")
    conn.commit()
    conn.close()

    return jsonify({"status": "success", **created_key}), 201

@app.post('/api/keys/<key_id>/roll')
def roll_key(key_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT env FROM api_keys WHERE id = ?', (key_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Key not found"}), 404

    generated = generate_api_key(row['env'])
    cur.execute(
        'UPDATE api_keys SET key_value = ?, key_hash = ?, prefix = ?, last_used = "Just now" WHERE id = ?',
        (generated['masked_prefix'], generated['key_hash'], generated['masked_prefix'], key_id),
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "key": generated['full_key'], "prefix": generated['masked_prefix']})


@app.post('/api/keys/verify')
def verify_key_endpoint():
    data = request.get_json(silent=True) or {}
    raw_key = request.headers.get('X-API-Key', '').strip() or str(data.get('key', '')).strip()
    required_cap = data.get('capability')
    record = verify_api_key(raw_key, required_capability=required_cap)
    if not record:
        return jsonify({"valid": False, "error": "Invalid, expired, or insufficient-scope API key"}), 401
    return jsonify({
        "valid": True,
        "id": record["id"],
        "name": record["name"],
        "env": record["env"],
        "scope": record["scope"],
        "expires_at": record.get("expires_at"),
    })

@app.delete('/api/keys/<key_id>')
def delete_key(key_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM api_keys WHERE id = ?', (key_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": key_id})

# =========================================================================
# ROLE-BASED TASKS & WORK ASSIGNMENT
# =========================================================================
@app.get('/api/tasks')
def list_tasks():
    user = get_current_user() or {'id': 'u_admin', 'role': 'admin'}
    status_filter = request.args.get('status', '').strip().lower()
    priority_filter = request.args.get('priority', '').strip().lower()
    conn = get_db()
    cur = conn.cursor()
    
    # If admin or operator, can see all tasks. Otherwise see assigned or created tasks.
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


@app.get('/api/tasks/<task_id>')
def get_task_endpoint(task_id):
    detail = get_task_detail(task_id)
    if not detail:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(detail)


@app.patch('/api/tasks/<task_id>')
def patch_task_endpoint(task_id):
    data = request.get_json(silent=True) or {}
    updated = update_task_fields(task_id, data)
    if not updated:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"status": "success", "task": updated})


@app.get('/api/tasks/<task_id>/comments')
def list_task_comments_endpoint(task_id):
    comments = list_task_comments(task_id)
    if comments is None:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"task_id": task_id, "count": len(comments), "comments": comments})


@app.post('/api/tasks/<task_id>/comments')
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

@app.post('/api/tasks')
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
    cur.execute('''
        INSERT INTO tasks (id, workspace_id, title, description, assigned_to_user_id, created_by_user_id, target_role, priority, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?)
    ''', (task_id, 'ws_enterprise_1', title, description, assigned_to, user['id'], target_role, priority, now, now))

    # Notify assignee
    if assigned_to:
        create_notification(conn, assigned_to, user['id'], 'New Task Assigned', f"You were assigned: {title} ({priority} Priority)", 'info')
    else:
        create_notification(conn, 'all', user['id'], 'New Team Work Item', f"New task created: {title}", 'info')

    log_audit(conn, user['id'], user['name'], 'TASK_CREATE', f"Created task {title} assigned to {assigned_to or 'team'}")
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "id": task_id, "title": title}), 201

@app.put('/api/tasks/<task_id>/status')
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
    
    # Notify creator
    if task['created_by_user_id'] and task['created_by_user_id'] != user['id']:
        create_notification(conn, task['created_by_user_id'], user['id'], 'Task Status Updated', f"{user['name']} changed '{task['title']}' to {new_status}", 'success')

    log_audit(conn, user['id'], user['name'], 'TASK_UPDATE', f"Updated task {task['title']} status to {new_status}")
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "task_id": task_id, "new_status": new_status})

@app.delete('/api/tasks/<task_id>')
def delete_task(task_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": task_id})

# =========================================================================
# AI CHAT SESSIONS & INTELLIGENCE
# =========================================================================
@app.get('/api/chats')
def list_chats():
    user = get_current_user() or {'id': 'u_admin'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM chats WHERE user_id = ? ORDER BY COALESCE(pinned, 0) DESC, updated_at DESC', (user['id'],))
    chats = []
    for r in cur.fetchall():
        chat_dict = dict(r)
        chat_dict['pinned'] = bool(chat_dict.get('pinned'))
        cur.execute('SELECT * FROM messages WHERE chat_id = ? ORDER BY created_at ASC', (chat_dict['id'],))
        chat_dict['messages'] = [dict(m) for m in cur.fetchall()]
        chats.append(chat_dict)
    conn.close()
    return jsonify(chats)


@app.get('/api/chats/search')
def search_chats_endpoint():
    user = get_current_user() or {'id': 'u_admin'}
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({"error": "Search query 'q' is required"}), 400
    hits = search_chat_messages(user['id'], q)
    return jsonify({"query": q, "count": len(hits), "results": hits})


@app.patch('/api/chats/<chat_id>')
def patch_chat_endpoint(chat_id):
    data = request.get_json(silent=True) or {}
    updated = update_chat_metadata(
        chat_id,
        title=data.get('title'),
        pinned=data.get('pinned'),
        model=data.get('model'),
    )
    if not updated:
        return jsonify({"error": "Chat not found"}), 404
    return jsonify({"status": "success", "chat": updated})


@app.get('/api/chats/<chat_id>/export')
def export_chat_endpoint(chat_id):
    fmt = request.args.get('format', 'markdown')
    try:
        exported = export_chat_transcript(chat_id, fmt=fmt)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    if not exported:
        return jsonify({"error": "Chat not found"}), 404
    payload, mimetype, filename = exported
    return Response(
        payload,
        mimetype=mimetype,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@app.post('/api/chats')
def create_chat():
    user = get_current_user() or {'id': 'u_admin'}
    data = request.get_json(silent=True) or {}
    title = data.get('title', '').strip() or f"AI Session #{uuid.uuid4().hex[:4]}"
    model = data.get('model', 'Nexa Reasoner Pro')

    chat_id = f"chat_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO chats (id, workspace_id, user_id, title, model, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (chat_id, 'ws_enterprise_1', user['id'], title, model, now, now))

    # Welcome message
    msg_id = f"m_{uuid.uuid4().hex[:8]}"
    welcome_text = "Hello! I am your NexaAI Enterprise Assistant. How can I assist with your documents, workflows, or analytical queries today?"
    cur.execute('''
        INSERT INTO messages (id, chat_id, sender, text, created_at)
        VALUES (?, ?, 'ai', ?, ?)
    ''', (msg_id, chat_id, welcome_text, now))

    conn.commit()
    conn.close()

    return jsonify({"status": "success", "id": chat_id, "title": title, "model": model}), 201

@app.post('/api/chats/<chat_id>/messages')
def send_chat_message(chat_id):
    user = get_current_user() or {'id': 'u_admin'}
    data = request.get_json(silent=True) or {}
    user_text = data.get('text', '').strip()
    model = data.get('model', 'Nexa Reasoner Pro')

    if not user_text:
        return jsonify({"error": "Message text is required"}), 400

    guardrail = evaluate_guardrails(user_text)
    if not guardrail["allowed"]:
        conn = get_db()
        log_audit(conn, user['id'], user.get('name', 'User'), 'GUARDRAIL_BLOCK', f"Blocked unsafe prompt in {chat_id}")
        conn.commit()
        conn.close()
        return jsonify({
            "error": "Prompt blocked by NexaAI security guardrails",
            "code": "guardrail_blocked",
            "guardrail": guardrail,
        }), 400

    now = datetime.now(timezone.utc).isoformat()
    rag_result = build_rag_grounded_reply(user_text, model)
    ai_text = rag_result["reply"]

    conn = get_db()
    cur = conn.cursor()

    # Save user message and grounded AI response atomically
    user_msg_id = f"m_{uuid.uuid4().hex[:8]}"
    cur.execute('''
        INSERT INTO messages (id, chat_id, sender, text, created_at)
        VALUES (?, ?, 'user', ?, ?)
    ''', (user_msg_id, chat_id, user_text, now))

    ai_msg_id = f"m_{uuid.uuid4().hex[:8]}"
    cur.execute('''
        INSERT INTO messages (id, chat_id, sender, text, created_at)
        VALUES (?, ?, 'ai', ?, ?)
    ''', (ai_msg_id, chat_id, ai_text, now))

    # Update chat updated_at and workspace token count
    cur.execute('UPDATE chats SET updated_at = ? WHERE id = ?', (now, chat_id))
    tokens_consumed = int((len(user_text) + len(ai_text)) * 1.3)
    cur.execute('UPDATE workspaces SET tokens_used = tokens_used + ?, requests_count = requests_count + 1 WHERE id = "ws_enterprise_1"', (tokens_consumed,))

    conn.commit()
    conn.close()

    return jsonify({
        "user_message": {"id": user_msg_id, "sender": "user", "text": user_text, "created_at": now},
        "ai_message": {"id": ai_msg_id, "sender": "ai", "text": ai_text, "created_at": now},
        "citations": rag_result["citations"],
        "grounded": rag_result["grounded"],
    })

def generate_backend_ai_response(prompt: str, model: str, conn) -> str:
    lower = prompt.lower()
    
    # RAG knowledge search check
    if 'document' in lower or 'rag' in lower or 'financial' in lower or 'soc2' in lower or 'compliance' in lower:
        cur = conn.cursor()
        cur.execute('SELECT name, content FROM documents LIMIT 2')
        docs = cur.fetchall()
        snippets = "\n".join([f"- **{d['name']}**: {d['content'][:140]}..." for d in docs])
        return f"### NexaAI RAG Context Retrieval\n\nI queried your indexed vector documents and synthesized the following findings:\n\n{snippets}\n\n```json\n{{\n  \"model\": \"{model}\",\n  \"retrieval_status\": \"grounded\",\n  \"latency\": \"24ms\"\n}}\n```\nWould you like me to extract specific metrics or cross-reference other company records?"

    if 'python' in lower or 'code' in lower or 'api' in lower or 'flask' in lower:
        return f"Here is a clean, production-grade endpoint pattern for your application:\n\n```python\nfrom flask import Flask, request, jsonify\n\napp = Flask(__name__)\n\n@app.route('/api/inference', methods=['POST'])\ndef run_inference():\n    data = request.get_json() or {{}}\n    query = data.get('query', '')\n    return jsonify({{\n        'status': 'success',\n        'model': '{model}',\n        'response': f'Processed: {{query}}'\n    }})\n```\nAll inputs are validated and returned with standard error codes."

    if 'agent' in lower or 'task' in lower or 'workflow' in lower:
        return f"### Autonomous Agent Orchestration\n\nUnder **{model}**, autonomous agents execute multi-step toolchains:\n\n1. **Query Decomposition**: Parses user goals into structured sub-tasks.\n2. **Tool Routing**: Dispatches parallel calls to Document Retrieval, Code Sandbox, or Webhooks.\n3. **Validation**: Verifies intermediate outputs against SLA thresholds."

    return f"I have processed your request utilizing **{model}**.\n\n* **Status**: Analysis verified against active workspace context.\n* **Execution**: Processed in 18ms with zero external latency.\n* **Next Step**: Ready for subsequent follow-up queries or automated workflow execution."

@app.post('/api/messages/<message_id>/feedback')
def submit_feedback_endpoint(message_id):
    user = get_current_user() or {'id': 'u_admin'}
    data = request.get_json(silent=True) or {}
    try:
        fb = submit_message_feedback(
            message_id=message_id,
            user_id=user['id'],
            rating=data.get('rating', ''),
            comment=data.get('comment', ''),
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    if not fb:
        return jsonify({"error": "Message not found"}), 404
    return jsonify({"status": "success", "feedback": fb}), 201


@app.get('/api/feedback/summary')
def feedback_summary_endpoint():
    return jsonify(get_feedback_summary())


@app.delete('/api/chats/<chat_id>')
def delete_chat(chat_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM messages WHERE chat_id = ?', (chat_id,))
    cur.execute('DELETE FROM chats WHERE id = ?', (chat_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": chat_id})

# =========================================================================
# NOTIFICATIONS & REAL-TIME SERVER-SENT EVENTS (SSE)
# =========================================================================
@app.get('/api/notifications')
def list_notifications():
    user = get_current_user() or {'id': 'u_admin'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM notifications WHERE recipient_id = ? OR recipient_id = "all" ORDER BY created_at DESC LIMIT 30', (user['id'],))
    notifs = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(notifs)

@app.put('/api/notifications/<notif_id>/read')
def mark_notification_read(notif_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE notifications SET is_read = 1 WHERE id = ?', (notif_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "id": notif_id})

@app.post('/api/notifications/mark-all-read')
def mark_all_notifications_read():
    user = get_current_user() or {'id': 'u_admin'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE notifications SET is_read = 1 WHERE recipient_id = ? OR recipient_id = "all"', (user['id'],))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

@app.get('/api/notifications/unread-count')
def unread_notifications_count_endpoint():
    user = get_current_user() or {'id': 'u_admin'}
    return jsonify({"user_id": user['id'], "unread_count": get_unread_count(user['id'])})


@app.post('/api/notifications/clear')
def clear_notifications_endpoint():
    user = get_current_user() or {'id': 'u_admin'}
    res = clear_user_notifications(user['id'])
    return jsonify({"status": "success", **res})


@app.delete('/api/notifications/<notif_id>')
def delete_notification_endpoint(notif_id):
    user = get_current_user() or {'id': 'u_admin'}
    if not delete_notification(notif_id, user['id']):
        return jsonify({"error": "Notification not found"}), 404
    return jsonify({"status": "success", "deleted": notif_id})


@app.get('/api/notifications/stream')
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
        # Send initial handshake ping
        yield f"event: ping\ndata: {json.dumps({'status': 'connected', 'user_id': uid})}\n\n"
        try:
            while True:
                try:
                    msg = client_queue.get(timeout=20)
                    yield msg
                except queue.Empty:
                    # Heartbeat keepalive
                    yield "event: heartbeat\ndata: {}\n\n"
        finally:
            with SSE_LOCK:
                if uid in SSE_SUBSCRIBERS and client_queue in SSE_SUBSCRIBERS[uid]:
                    SSE_SUBSCRIBERS[uid].remove(client_queue)

    return Response(event_stream(), mimetype="text/event-stream")

# =========================================================================
# BILLING & INVOICES
# =========================================================================
@app.get('/api/billing/estimate')
def billing_estimate_endpoint():
    return jsonify(calculate_metered_bill())


@app.post('/api/billing/invoices/generate')
def generate_invoice_endpoint():
    user = get_current_user()
    enforce_permission(user, 'billing:manage')
    data = request.get_json(silent=True) or {}
    status = validate_enum(data.get('status', 'Paid'), ('Paid', 'Pending', 'Void'), 'status', default='Paid')
    invoice = generate_invoice(status=status)
    return jsonify({"status": "success", "invoice": invoice}), 201


@app.get('/api/billing/export')
def export_billing_endpoint():
    csv_data = export_invoices_csv()
    return Response(
        csv_data,
        mimetype='text/csv; charset=utf-8',
        headers={"Content-Disposition": 'attachment; filename="nexa_invoices.csv"'},
    )


@app.get('/api/quotas/status')
def quota_status_endpoint():
    """Return workspace token, agent, and document quota utilization."""
    return jsonify(get_quota_status())


@app.get('/api/billing')
def get_billing_info():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM workspaces WHERE id = "ws_enterprise_1"')
    ws = dict(cur.fetchone())
    cur.execute('SELECT * FROM invoices ORDER BY invoice_date DESC')
    invoices = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({"workspace": ws, "invoices": invoices})

@app.post('/api/billing/plan')
def update_billing_plan():
    user = get_current_user()
    enforce_permission(user, 'billing:manage')
    data = request.get_json(silent=True) or {}
    tier = data.get('tier', 'Pro')
    limits = {'Starter': 50000, 'Pro': 500000, 'Enterprise': 5000000}
    prices = {'Starter': 0.0, 'Pro': 49.0, 'Enterprise': 299.0}

    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE workspaces SET tier = ?, token_limit = ?, plan_price = ? WHERE id = "ws_enterprise_1"',
                (tier, limits.get(tier, 500000), prices.get(tier, 49.0)))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "tier": tier, "limit": limits.get(tier)})

# =========================================================================
# SYSTEM HEALTH & EXTENDED DIAGNOSTICS
# =========================================================================
@app.get('/api/health')
def health_check():
    return jsonify({
        "status": "ok",
        "service": "NexaAI Full-Stack Platform",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": "SQLite (Connected)"
    })

@app.get('/api/system/diagnostics')
def system_diagnostics():
    conn = get_db()
    cur = conn.cursor()
    counts = {}
    for table in ['users', 'documents', 'agents', 'prompts', 'api_keys', 'tasks', 'chats', 'notifications']:
        cur.execute(f'SELECT COUNT(*) FROM {table}')
        counts[table] = cur.fetchone()[0]
    conn.close()

    return jsonify({
        "status": "healthy",
        "uptime_seconds": 3600,
        "database_records": counts,
        "memory_sync": "Active",
        "sse_subscribers": sum(len(q_list) for q_list in SSE_SUBSCRIBERS.values())
    })


@app.get('/api/health/extended')
@app.get('/api/system/info')
def extended_health():
    """Return extended runtime diagnostics and database record counts."""
    diag = get_system_diagnostics()
    conn = get_db()
    cur = conn.cursor()
    counts = {}
    for table in ['users', 'documents', 'agents', 'prompts', 'api_keys', 'tasks', 'chats', 'notifications']:
        cur.execute(f'SELECT COUNT(*) FROM {table}')
        counts[table] = cur.fetchone()[0]
    conn.close()
    diag["store_counts"] = counts
    return jsonify(diag)


@app.post('/api/echo')
def echo_message():
    """Echo JSON payload for lightweight API connectivity diagnostics."""
    data = request.get_json(silent=True) or {}
    return jsonify({
        "reply": "NexaAI received your request.",
        "input": data.get("message", ""),
        "status": "ok"
    })


@app.get('/api/system/migrations')
def system_migrations():
    """Return applied and pending database schema migrations."""
    run_migrations()
    return jsonify(get_migration_status())


@app.get('/metrics')
def prometheus_metrics_endpoint():
    """Expose Prometheus-compatible plain text metrics."""
    return Response(render_prometheus_text(), mimetype='text/plain; version=0.0.4; charset=utf-8')


@app.get('/api/metrics/summary')
def metrics_summary_endpoint():
    return jsonify(metrics_collector.snapshot())


@app.get('/api/admin/backup')
def admin_backup_endpoint():
    user = get_current_user()
    enforce_permission(user, 'system:admin')
    snapshot = create_workspace_snapshot()
    conn = get_db()
    log_audit(conn, user['id'], user['name'], 'ADMIN_BACKUP', f"Exported workspace snapshot ({snapshot['checksum_sha256'][:12]})")
    conn.commit()
    conn.close()
    return jsonify(snapshot)


@app.post('/api/admin/backup/verify')
def admin_backup_verify_endpoint():
    user = get_current_user()
    enforce_permission(user, 'system:admin')
    payload = request.get_json(silent=True) or {}
    valid = verify_snapshot_checksum(payload)
    return jsonify({"valid": valid, "status": "verified" if valid else "tampered_or_invalid"})


@app.post('/api/contact')
def submit_contact_endpoint():
    """Persist public landing page contact inquiry and alert operators."""
    payload = request.get_json(silent=True) or {}
    record = submit_contact_inquiry(
        name=payload.get('name', ''),
        email=payload.get('email', ''),
        message=payload.get('message', ''),
        company=payload.get('company', ''),
        topic=payload.get('topic', 'General'),
    )
    conn = get_db()
    for recipient in ('u_admin', 'u_operator'):
        create_notification(
            conn,
            recipient,
            'system',
            f"New Contact Inquiry: {record['topic']}",
            f"{record['name']} ({record['email']}) submitted an inquiry.",
            'info',
        )
    log_audit(conn, 'system', record['name'], 'CONTACT_SUBMITTED', f"Inquiry {record['id']} submitted")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "inquiry": record}), 201


@app.get('/api/contact')
def list_contact_endpoint():
    user = get_current_user()
    enforce_permission(user, 'audit:read')
    status = request.args.get('status')
    inquiries = list_contact_inquiries(status=status)
    return jsonify({"inquiries": inquiries, "total": len(inquiries)})


@app.patch('/api/contact/<inquiry_id>')
def update_contact_endpoint(inquiry_id):
    user = get_current_user()
    enforce_permission(user, 'audit:read')
    payload = request.get_json(silent=True) or {}
    updated = update_inquiry_status(inquiry_id, payload.get('status', ''))
    return jsonify({"status": "success", "inquiry": updated})


@app.get('/api/search')
def unified_search_endpoint():
    """Unified spotlight search across workspace documents, agents, prompts, chats, and tasks."""
    q = request.args.get('q', '')
    raw_types = request.args.get('types', '')
    types = [t for t in raw_types.split(',') if t.strip()] if raw_types.strip() else None
    limit = request.args.get('limit', 20, type=int) or 20
    return jsonify(unified_search(q, types=types, limit=limit))


@app.get('/api/experiments')
def list_experiments_endpoint():
    return jsonify({"experiments": list_experiments()})


@app.post('/api/experiments')
def create_experiment_endpoint():
    data = request.get_json(silent=True) or {}
    exp = create_experiment(
        name=data.get('name', 'Model A/B Test'),
        variant_a=data.get('variant_a', 'Nexa Reasoner Pro'),
        variant_b=data.get('variant_b', 'Nexa Flash 2.0'),
        split_pct=int(data.get('split_pct', 50)),
    )
    return jsonify({"status": "success", "experiment": exp}), 201


@app.post('/api/experiments/<exp_id>/assign')
def assign_experiment_endpoint(exp_id):
    data = request.get_json(silent=True) or {}
    subject = str(data.get('subject_id', 'u_admin')).strip() or 'u_admin'
    res = assign_experiment_variant(exp_id, subject)
    if not res:
        return jsonify({"error": "Experiment not found"}), 404
    return jsonify(res)


@app.post('/api/experiments/<exp_id>/convert')
def convert_experiment_endpoint(exp_id):
    data = request.get_json(silent=True) or {}
    try:
        res = record_experiment_conversion(exp_id, data.get('variant', ''))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    if not res:
        return jsonify({"error": "Experiment not found"}), 404
    return jsonify({"status": "success", "experiment": res})


@app.get('/api/settings')
def get_settings_endpoint():
    return jsonify(get_workspace_settings())


@app.put('/api/settings')
def update_settings_endpoint():
    user = get_current_user()
    enforce_permission(user, 'system:admin')
    data = request.get_json(silent=True) or {}
    updated = update_workspace_settings(data.get('settings', data), actor_name=user['name'])
    conn = get_db()
    log_audit(conn, user['id'], user['name'], 'SETTINGS_UPDATE', "Updated workspace governance settings")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", **updated})


@app.get('/api/feature-flags')
def list_feature_flags_endpoint():
    return jsonify({"flags": list_feature_flags()})


@app.post('/api/feature-flags')
def upsert_feature_flag_endpoint():
    user = get_current_user()
    enforce_permission(user, 'system:admin')
    data = request.get_json(silent=True) or {}
    try:
        flag = upsert_feature_flag(
            flag_key=data.get('flag_key', ''),
            enabled=bool(data.get('enabled', True)),
            rollout_pct=int(data.get('rollout_pct', 100)),
            allowed_roles=data.get('allowed_roles'),
            description=data.get('description', ''),
        )
        return jsonify({"status": "success", "flag": flag}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422


@app.get('/api/feature-flags/evaluate/<flag_key>')
def evaluate_feature_flag_endpoint(flag_key):
    user = get_current_user() or {'id': 'u_admin', 'role': 'admin'}
    return jsonify(evaluate_flag(flag_key, user_id=user['id'], user_role=user.get('role', 'member')))


@app.get('/api/marketplace')
def list_marketplace_endpoint():
    cat = request.args.get('category')
    plugins = list_marketplace_plugins(category=cat)
    return jsonify({"count": len(plugins), "plugins": plugins})


@app.post('/api/marketplace/<plugin_id>/install')
def install_marketplace_plugin_endpoint(plugin_id):
    user = get_current_user() or {'id': 'u_admin'}
    data = request.get_json(silent=True) or {}
    installed = install_plugin(plugin_id, user['id'], config_dict=data.get('config'))
    if not installed:
        return jsonify({"error": "Plugin not found in marketplace catalog"}), 404
    return jsonify({"status": "success", "plugin": installed}), 201


@app.post('/api/marketplace/<plugin_id>/toggle')
def toggle_marketplace_plugin_endpoint(plugin_id):
    enabled = toggle_plugin(plugin_id)
    if enabled is None:
        return jsonify({"error": "Plugin is not installed"}), 404
    return jsonify({"status": "success", "plugin_id": plugin_id, "enabled": enabled})


@app.delete('/api/marketplace/<plugin_id>')
def uninstall_marketplace_plugin_endpoint(plugin_id):
    if not uninstall_plugin(plugin_id):
        return jsonify({"error": "Plugin is not installed"}), 404
    return jsonify({"status": "success", "uninstalled": plugin_id})


@app.get('/api/jobs')
def list_jobs_endpoint():
    return jsonify(list_scheduled_jobs())


@app.post('/api/jobs')
def create_job_endpoint():
    data = request.get_json(silent=True) or {}
    try:
        job = create_scheduled_job(
            name=data.get('name', 'Recurring Job'),
            cron_expr=data.get('cron_expr', '0 2 * * *'),
            target_type=data.get('target_type', 'reindex'),
            target_id=data.get('target_id', 'all'),
            payload=data.get('payload'),
        )
        return jsonify({"status": "success", "job": job}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422


@app.post('/api/jobs/<job_id>/toggle')
def toggle_job_endpoint(job_id):
    enabled = toggle_scheduled_job(job_id)
    if enabled is None:
        return jsonify({"error": "Scheduled job not found"}), 404
    return jsonify({"status": "success", "enabled": enabled})


@app.post('/api/jobs/<job_id>/trigger')
def trigger_job_endpoint(job_id):
    user = get_current_user() or {'id': 'u_operator'}
    res = trigger_scheduled_job(job_id, user_id=user['id'])
    if res is None:
        return jsonify({"error": "Scheduled job not found"}), 404
    return jsonify(res)


@app.delete('/api/jobs/<job_id>')
def delete_job_endpoint(job_id):
    if not delete_scheduled_job(job_id):
        return jsonify({"error": "Scheduled job not found"}), 404
    return jsonify({"status": "success", "deleted": job_id})


@app.get('/api/webhooks')
def list_webhooks_endpoint():
    return jsonify(list_webhooks())


@app.post('/api/webhooks')
def create_webhook_endpoint():
    data = request.get_json(silent=True) or {}
    try:
        wh = register_webhook(
            name=data.get('name', 'Webhook'),
            target_url=data.get('target_url', ''),
            events=data.get('events', ['*']),
        )
        return jsonify({"status": "success", "webhook": wh}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422


@app.post('/api/webhooks/dispatch')
def dispatch_webhook_endpoint():
    data = request.get_json(silent=True) or {}
    event_type = sanitize_text(data.get('event_type', ''), max_length=80)
    if not event_type:
        return jsonify({"error": "event_type is required"}), 400
    receipts = dispatch_webhook_event(event_type, data.get('payload') or {})
    return jsonify({"status": "success", "dispatched": len(receipts), "receipts": receipts})


@app.get('/api/webhooks/<webhook_id>/deliveries')
def list_webhook_deliveries_endpoint(webhook_id):
    deliveries = list_webhook_deliveries(webhook_id)
    if deliveries is None:
        return jsonify({"error": "Webhook not found"}), 404
    return jsonify({"webhook_id": webhook_id, "count": len(deliveries), "deliveries": deliveries})


@app.delete('/api/webhooks/<webhook_id>')
def delete_webhook_endpoint(webhook_id):
    if not delete_webhook(webhook_id):
        return jsonify({"error": "Webhook not found"}), 404
    return jsonify({"status": "success", "deleted": webhook_id})


@app.get('/api/rbac/permissions')
def rbac_permissions():
    """Return current user's RBAC permissions and full role matrix."""
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    role = user.get('role', 'member')
    return jsonify({
        "user_id": user['id'],
        "role": role,
        "permissions": get_role_permissions(role),
        "matrix": get_rbac_matrix(),
    })


@app.get('/api/rate-limits/status')
def rate_limit_status():
    """Return active sliding-window rate limiter telemetry."""
    return jsonify({
        "enabled": app.config.get("RATE_LIMIT_ENABLED", True),
        "default_limit_per_minute": app.config.get("RATE_LIMIT_MAX", 120),
        "stats": rate_limiter.stats(),
    })


@app.route('/favicon.ico')
def favicon():
    return ('', 204)

if __name__ == '__main__':
    init_db()
    print("Starting NexaAI Full-Stack REST API Server on http://0.0.0.0:8000")
    app.run(host='0.0.0.0', port=8000, debug=False, threaded=True)
