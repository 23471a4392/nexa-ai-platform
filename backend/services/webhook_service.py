"""Outbound webhook registry and HMAC-SHA256 payload signing service."""
import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from utils.validators import sanitize_text


def sign_webhook_payload(secret: str, payload_str: str) -> str:
    """Sign serialized JSON payload using HMAC-SHA256."""
    digest = hmac.new(secret.encode("utf-8"), payload_str.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_webhook_signature(secret: str, payload_str: str, signature: str) -> bool:
    """Verify HMAC-SHA256 webhook signature in constant time."""
    expected = sign_webhook_payload(secret, payload_str)
    return hmac.compare_digest(expected, signature or "")


def register_webhook(name: str, target_url: str, events: List[str]) -> Dict[str, Any]:
    """Validate and register an outbound webhook subscription."""
    clean_url = sanitize_text(target_url, max_length=300)
    if not (clean_url.startswith("https://") or clean_url.startswith("http://")):
        raise ValueError("Webhook target_url must start with http:// or https://")
    clean_name = sanitize_text(name, max_length=120) or "Webhook Endpoint"
    clean_events = [str(e).strip() for e in (events or ["*"]) if str(e).strip()] or ["*"]

    wh_id = f"wh_{uuid.uuid4().hex[:8]}"
    secret = f"whsec_{secrets.token_hex(16)}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    conn.execute(
        """
        INSERT INTO webhooks (id, name, target_url, events_json, secret, active, created_at)
        VALUES (?, ?, ?, ?, ?, 1, ?)
        """,
        (wh_id, clean_name, clean_url, json.dumps(clean_events), secret, now),
    )
    conn.commit()
    conn.close()
    return {
        "id": wh_id,
        "name": clean_name,
        "target_url": clean_url,
        "events": clean_events,
        "secret": secret,
        "active": True,
        "created_at": now,
    }


def list_webhooks() -> List[Dict[str, Any]]:
    conn = get_db()
    rows = conn.execute("SELECT id, name, target_url, events_json, active, created_at FROM webhooks ORDER BY created_at DESC").fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["events"] = json.loads(d.pop("events_json", None) or "[]")
        d["active"] = bool(d["active"])
        out.append(d)
    return out


def delete_webhook(webhook_id: str) -> bool:
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM webhooks WHERE id = ?", (webhook_id,))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def dispatch_webhook_event(event_type: str, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Sign and record outbound delivery receipts for all active matching webhooks."""
    conn = get_db()
    rows = conn.execute("SELECT * FROM webhooks WHERE active = 1").fetchall()
    now = datetime.now(timezone.utc).isoformat()
    payload_str = json.dumps({"event": event_type, "timestamp": now, "data": payload}, sort_keys=True)

    receipts: List[Dict[str, Any]] = []
    for r in rows:
        events = json.loads(r["events_json"] or "[]")
        if "*" not in events and event_type not in events:
            continue
        sig = sign_webhook_payload(r["secret"], payload_str)
        deliv_id = f"deliv_{uuid.uuid4().hex[:10]}"
        conn.execute(
            """
            INSERT INTO webhook_deliveries (id, webhook_id, event_type, payload_json, signature, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'signed_queued', ?)
            """,
            (deliv_id, r["id"], event_type, payload_str, sig, now),
        )
        receipts.append({
            "delivery_id": deliv_id,
            "webhook_id": r["id"],
            "target_url": r["target_url"],
            "event_type": event_type,
            "signature": sig,
            "status": "signed_queued",
        })
    conn.commit()
    conn.close()
    return receipts


def list_webhook_deliveries(webhook_id: str) -> Optional[List[Dict[str, Any]]]:
    conn = get_db()
    exists = conn.execute("SELECT id FROM webhooks WHERE id = ?", (webhook_id,)).fetchone()
    if not exists:
        conn.close()
        return None
    rows = conn.execute(
        "SELECT * FROM webhook_deliveries WHERE webhook_id = ? ORDER BY created_at DESC LIMIT 30",
        (webhook_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
