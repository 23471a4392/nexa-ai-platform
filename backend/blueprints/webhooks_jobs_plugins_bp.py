"""Marketplace plugins, cron job scheduler, and outbound webhooks routes."""
from __future__ import annotations

from flask import Blueprint, jsonify, request

from core_helpers import get_current_user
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
from services.webhook_service import (
    delete_webhook,
    dispatch_webhook_event,
    list_webhook_deliveries,
    list_webhooks,
    register_webhook,
)
from utils.validators import sanitize_text

webhooks_jobs_plugins_bp = Blueprint("webhooks_jobs_plugins_bp", __name__)


@webhooks_jobs_plugins_bp.get('/api/marketplace')
def list_marketplace_endpoint():
    cat = request.args.get('category')
    plugins = list_marketplace_plugins(category=cat)
    return jsonify({"count": len(plugins), "plugins": plugins})


@webhooks_jobs_plugins_bp.post('/api/marketplace/<plugin_id>/install')
def install_marketplace_plugin_endpoint(plugin_id):
    user = get_current_user() or {'id': 'u_admin'}
    data = request.get_json(silent=True) or {}
    installed = install_plugin(plugin_id, user['id'], config_dict=data.get('config'))
    if not installed:
        return jsonify({"error": "Plugin not found in marketplace catalog"}), 404
    return jsonify({"status": "success", "plugin": installed}), 201


@webhooks_jobs_plugins_bp.post('/api/marketplace/<plugin_id>/toggle')
def toggle_marketplace_plugin_endpoint(plugin_id):
    enabled = toggle_plugin(plugin_id)
    if enabled is None:
        return jsonify({"error": "Plugin is not installed"}), 404
    return jsonify({"status": "success", "plugin_id": plugin_id, "enabled": enabled})


@webhooks_jobs_plugins_bp.delete('/api/marketplace/<plugin_id>')
def uninstall_marketplace_plugin_endpoint(plugin_id):
    if not uninstall_plugin(plugin_id):
        return jsonify({"error": "Plugin is not installed"}), 404
    return jsonify({"status": "success", "uninstalled": plugin_id})


@webhooks_jobs_plugins_bp.get('/api/jobs')
def list_jobs_endpoint():
    return jsonify(list_scheduled_jobs())


@webhooks_jobs_plugins_bp.post('/api/jobs')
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


@webhooks_jobs_plugins_bp.post('/api/jobs/<job_id>/toggle')
def toggle_job_endpoint(job_id):
    enabled = toggle_scheduled_job(job_id)
    if enabled is None:
        return jsonify({"error": "Scheduled job not found"}), 404
    return jsonify({"status": "success", "enabled": enabled})


@webhooks_jobs_plugins_bp.post('/api/jobs/<job_id>/trigger')
def trigger_job_endpoint(job_id):
    user = get_current_user() or {'id': 'u_operator'}
    res = trigger_scheduled_job(job_id, user_id=user['id'])
    if res is None:
        return jsonify({"error": "Scheduled job not found"}), 404
    return jsonify(res)


@webhooks_jobs_plugins_bp.delete('/api/jobs/<job_id>')
def delete_job_endpoint(job_id):
    if not delete_scheduled_job(job_id):
        return jsonify({"error": "Scheduled job not found"}), 404
    return jsonify({"status": "success", "deleted": job_id})


@webhooks_jobs_plugins_bp.get('/api/webhooks')
def list_webhooks_endpoint():
    return jsonify(list_webhooks())


@webhooks_jobs_plugins_bp.post('/api/webhooks')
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


@webhooks_jobs_plugins_bp.post('/api/webhooks/dispatch')
def dispatch_webhook_endpoint():
    data = request.get_json(silent=True) or {}
    event_type = sanitize_text(data.get('event_type', ''), max_length=80)
    if not event_type:
        return jsonify({"error": "event_type is required"}), 400
    receipts = dispatch_webhook_event(event_type, data.get('payload') or {})
    return jsonify({"status": "success", "dispatched": len(receipts), "receipts": receipts})


@webhooks_jobs_plugins_bp.get('/api/webhooks/<webhook_id>/deliveries')
def list_webhook_deliveries_endpoint(webhook_id):
    deliveries = list_webhook_deliveries(webhook_id)
    if deliveries is None:
        return jsonify({"error": "Webhook not found"}), 404
    return jsonify({"webhook_id": webhook_id, "count": len(deliveries), "deliveries": deliveries})


@webhooks_jobs_plugins_bp.delete('/api/webhooks/<webhook_id>')
def delete_webhook_endpoint(webhook_id):
    if not delete_webhook(webhook_id):
        return jsonify({"error": "Webhook not found"}), 404
    return jsonify({"status": "success", "deleted": webhook_id})
