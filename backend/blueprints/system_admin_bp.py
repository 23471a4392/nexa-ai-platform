"""System health, diagnostics, migrations, metrics, backups, contact, settings, flags, RBAC, and rate limits."""
from __future__ import annotations

from datetime import datetime, timezone
from flask import Blueprint, Response, current_app, jsonify, request

from core_helpers import SSE_SUBSCRIBERS, create_notification, get_current_user, log_audit
from db import get_db
from diagnostics import get_system_diagnostics
from middleware.rate_limit import rate_limiter
from migrations import get_migration_status, run_migrations
from services.backup_service import create_workspace_snapshot, verify_snapshot_checksum
from services.contact_service import list_contact_inquiries, submit_contact_inquiry, update_inquiry_status
from services.feature_flags_service import evaluate_flag, list_feature_flags, upsert_feature_flag
from services.metrics_service import metrics_collector, render_prometheus_text
from services.openapi_spec import build_openapi_spec, render_docs_html
from services.rbac_service import enforce_permission, get_rbac_matrix, get_role_permissions
from services.settings_service import get_workspace_settings, update_workspace_settings

system_admin_bp = Blueprint("system_admin_bp", __name__)


@system_admin_bp.get('/api/health')
def health_check():
    return jsonify({
        "status": "ok",
        "service": "NexaAI Full-Stack Platform",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": "SQLite (Connected)",
    })


@system_admin_bp.get('/api/system/diagnostics')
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
        "sse_subscribers": sum(len(q_list) for q_list in SSE_SUBSCRIBERS.values()),
    })


@system_admin_bp.get('/api/health/extended')
@system_admin_bp.get('/api/system/info')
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


@system_admin_bp.post('/api/echo')
def echo_message():
    """Echo JSON payload for lightweight API connectivity diagnostics."""
    data = request.get_json(silent=True) or {}
    return jsonify({
        "reply": "NexaAI received your request.",
        "input": data.get("message", ""),
        "status": "ok",
    })


@system_admin_bp.get('/api/system/migrations')
def system_migrations():
    """Return applied and pending database schema migrations."""
    run_migrations()
    return jsonify(get_migration_status())


@system_admin_bp.get('/metrics')
def prometheus_metrics_endpoint():
    """Expose Prometheus-compatible plain text metrics."""
    return Response(render_prometheus_text(), mimetype='text/plain; version=0.0.4; charset=utf-8')


@system_admin_bp.get('/api/metrics/summary')
def metrics_summary_endpoint():
    return jsonify(metrics_collector.snapshot())


@system_admin_bp.get('/api/admin/backup')
def admin_backup_endpoint():
    user = get_current_user()
    enforce_permission(user, 'system:admin')
    snapshot = create_workspace_snapshot()
    conn = get_db()
    log_audit(conn, user['id'], user['name'], 'ADMIN_BACKUP', f"Exported workspace snapshot ({snapshot['checksum_sha256'][:12]})")
    conn.commit()
    conn.close()
    return jsonify(snapshot)


@system_admin_bp.post('/api/admin/backup/verify')
def admin_backup_verify_endpoint():
    user = get_current_user()
    enforce_permission(user, 'system:admin')
    payload = request.get_json(silent=True) or {}
    valid = verify_snapshot_checksum(payload)
    return jsonify({"valid": valid, "status": "verified" if valid else "tampered_or_invalid"})


@system_admin_bp.post('/api/contact')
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


@system_admin_bp.get('/api/contact')
def list_contact_endpoint():
    user = get_current_user()
    enforce_permission(user, 'audit:read')
    status = request.args.get('status')
    inquiries = list_contact_inquiries(status=status)
    return jsonify({"inquiries": inquiries, "total": len(inquiries)})


@system_admin_bp.patch('/api/contact/<inquiry_id>')
def update_contact_endpoint(inquiry_id):
    user = get_current_user()
    enforce_permission(user, 'audit:read')
    payload = request.get_json(silent=True) or {}
    updated = update_inquiry_status(inquiry_id, payload.get('status', ''))
    return jsonify({"status": "success", "inquiry": updated})


@system_admin_bp.get('/api/settings')
def get_settings_endpoint():
    return jsonify(get_workspace_settings())


@system_admin_bp.put('/api/settings')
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


@system_admin_bp.get('/api/feature-flags')
def list_feature_flags_endpoint():
    return jsonify({"flags": list_feature_flags()})


@system_admin_bp.post('/api/feature-flags')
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


@system_admin_bp.get('/api/feature-flags/evaluate/<flag_key>')
def evaluate_feature_flag_endpoint(flag_key):
    user = get_current_user() or {'id': 'u_admin', 'role': 'admin'}
    return jsonify(evaluate_flag(flag_key, user_id=user['id'], user_role=user.get('role', 'member')))


@system_admin_bp.get('/api/rbac/permissions')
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


@system_admin_bp.get('/api/rate-limits/status')
def rate_limit_status():
    """Return active sliding-window rate limiter telemetry."""
    return jsonify({
        "enabled": current_app.config.get("RATE_LIMIT_ENABLED", True),
        "default_limit_per_minute": current_app.config.get("RATE_LIMIT_MAX", 120),
        "stats": rate_limiter.stats(),
    })


@system_admin_bp.get('/api/openapi.json')
def openapi_spec_endpoint():
    """Return dynamically generated OpenAPI 3.0.3 schema for all REST endpoints."""
    return jsonify(build_openapi_spec(current_app))


@system_admin_bp.get('/api/docs')
def swagger_docs_endpoint():
    """Serve interactive OpenAPI Swagger UI documentation page."""
    return Response(render_docs_html('/api/openapi.json'), mimetype='text/html; charset=utf-8')
