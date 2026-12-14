"""Dashboard telemetry, analytics, audit logs, unified search, and A/B experiments routes."""
from __future__ import annotations

from flask import Blueprint, Response, jsonify, request

from core_helpers import get_current_user
from db import get_db
from services.analytics_service import get_model_usage_breakdown, get_timeseries_analytics
from services.audit_service import export_audit_logs, query_audit_logs
from services.experiment_service import (
    assign_experiment_variant,
    create_experiment,
    list_experiments,
    record_experiment_conversion,
)
from services.global_search import unified_search

analytics_audit_bp = Blueprint("analytics_audit_bp", __name__)


@analytics_audit_bp.get('/api/dashboard')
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
            "active_users": ws.get('active_users', 1284),
        },
        "user_role": user['role'],
    })


@analytics_audit_bp.get('/api/analytics/timeseries')
def analytics_timeseries_endpoint():
    tf = request.args.get('timeframe', '30d')
    return jsonify(get_timeseries_analytics(timeframe=tf))


@analytics_audit_bp.get('/api/analytics/models')
def analytics_models_endpoint():
    return jsonify(get_model_usage_breakdown())


@analytics_audit_bp.get('/api/audit-logs')
def get_audit_logs():
    action = request.args.get('action')
    user_id = request.args.get('user_id')
    search = request.args.get('search')
    limit = int(request.args.get('limit', 25))
    offset = int(request.args.get('offset', 0))
    return jsonify(query_audit_logs(action=action, user_id=user_id, search=search, limit=limit, offset=offset)['logs'])


@analytics_audit_bp.get('/api/audit-logs/query')
def query_audit_logs_endpoint():
    return jsonify(query_audit_logs(
        action=request.args.get('action'),
        user_id=request.args.get('user_id'),
        search=request.args.get('search'),
        limit=int(request.args.get('limit', 25)),
        offset=int(request.args.get('offset', 0)),
    ))


@analytics_audit_bp.get('/api/audit-logs/export')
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


@analytics_audit_bp.get('/api/search')
def unified_search_endpoint():
    """Unified spotlight search across workspace documents, agents, prompts, chats, and tasks."""
    q = request.args.get('q', '')
    raw_types = request.args.get('types', '')
    types = [t for t in raw_types.split(',') if t.strip()] if raw_types.strip() else None
    limit = request.args.get('limit', 20, type=int) or 20
    return jsonify(unified_search(q, types=types, limit=limit))


@analytics_audit_bp.get('/api/experiments')
def list_experiments_endpoint():
    return jsonify({"experiments": list_experiments()})


@analytics_audit_bp.post('/api/experiments')
def create_experiment_endpoint():
    data = request.get_json(silent=True) or {}
    exp = create_experiment(
        name=data.get('name', 'Model A/B Test'),
        variant_a=data.get('variant_a', 'Nexa Reasoner Pro'),
        variant_b=data.get('variant_b', 'Nexa Flash 2.0'),
        split_pct=int(data.get('split_pct', 50)),
    )
    return jsonify({"status": "success", "experiment": exp}), 201


@analytics_audit_bp.post('/api/experiments/<exp_id>/assign')
def assign_experiment_endpoint(exp_id):
    data = request.get_json(silent=True) or {}
    subject = str(data.get('subject_id', 'u_admin')).strip() or 'u_admin'
    res = assign_experiment_variant(exp_id, subject)
    if not res:
        return jsonify({"error": "Experiment not found"}), 404
    return jsonify(res)


@analytics_audit_bp.post('/api/experiments/<exp_id>/convert')
def convert_experiment_endpoint(exp_id):
    data = request.get_json(silent=True) or {}
    try:
        res = record_experiment_conversion(exp_id, data.get('variant', ''))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    if not res:
        return jsonify({"error": "Experiment not found"}), 404
    return jsonify({"status": "success", "experiment": res})
