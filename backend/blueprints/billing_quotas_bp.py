"""Billing, metered invoices, workspace quotas, and developer API keys routes."""
from __future__ import annotations

from flask import Blueprint, Response, jsonify, request

from core_helpers import get_current_user, log_audit
from db import get_db
from services.apikey_service import create_api_key_record, generate_api_key, verify_api_key
from services.billing_service import calculate_metered_bill, export_invoices_csv, generate_invoice
from services.quota_service import get_quota_status
from services.rbac_service import enforce_permission
from utils.validators import sanitize_text, validate_enum

billing_quotas_bp = Blueprint("billing_quotas_bp", __name__)


@billing_quotas_bp.get('/api/keys')
def list_keys():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT id, name, prefix, env, scope, expires_at, revoked, last_used, created_at FROM api_keys ORDER BY created_at DESC')
    keys = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(keys)


@billing_quotas_bp.post('/api/keys')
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


@billing_quotas_bp.post('/api/keys/<key_id>/roll')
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


@billing_quotas_bp.post('/api/keys/verify')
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


@billing_quotas_bp.delete('/api/keys/<key_id>')
def delete_key(key_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM api_keys WHERE id = ?', (key_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": key_id})


@billing_quotas_bp.get('/api/billing/estimate')
def billing_estimate_endpoint():
    return jsonify(calculate_metered_bill())


@billing_quotas_bp.post('/api/billing/invoices/generate')
def generate_invoice_endpoint():
    user = get_current_user()
    enforce_permission(user, 'billing:manage')
    data = request.get_json(silent=True) or {}
    status = validate_enum(data.get('status', 'Paid'), ('Paid', 'Pending', 'Void'), 'status', default='Paid')
    invoice = generate_invoice(status=status)
    return jsonify({"status": "success", "invoice": invoice}), 201


@billing_quotas_bp.get('/api/billing/export')
def export_billing_endpoint():
    csv_data = export_invoices_csv()
    return Response(
        csv_data,
        mimetype='text/csv; charset=utf-8',
        headers={"Content-Disposition": 'attachment; filename="nexa_invoices.csv"'},
    )


@billing_quotas_bp.get('/api/quotas/status')
def quota_status_endpoint():
    """Return workspace token, agent, and document quota utilization."""
    return jsonify(get_quota_status())


@billing_quotas_bp.get('/api/billing')
def get_billing_info():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM workspaces WHERE id = "ws_enterprise_1"')
    ws = dict(cur.fetchone())
    cur.execute('SELECT * FROM invoices ORDER BY invoice_date DESC')
    invoices = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({"workspace": ws, "invoices": invoices})


@billing_quotas_bp.post('/api/billing/plan')
def update_billing_plan():
    user = get_current_user()
    enforce_permission(user, 'billing:manage')
    data = request.get_json(silent=True) or {}
    tier = data.get('tier', 'Pro')
    limits = {'Starter': 50000, 'Pro': 500000, 'Enterprise': 5000000}
    prices = {'Starter': 0.0, 'Pro': 49.0, 'Enterprise': 299.0}

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'UPDATE workspaces SET tier = ?, token_limit = ?, plan_price = ? WHERE id = "ws_enterprise_1"',
        (tier, limits.get(tier, 500000), prices.get(tier, 49.0)),
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "tier": tier, "limit": limits.get(tier)})
