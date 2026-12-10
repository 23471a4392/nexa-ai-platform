"""Metered billing cost calculator, invoice generator, and CSV export service."""
import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from db import get_db

OVERAGE_RATE_PER_1K_TOKENS = 0.0025


def calculate_metered_bill(workspace_id: str = "ws_enterprise_1") -> Dict[str, Any]:
    """Calculate current period base subscription and metered usage charges."""
    conn = get_db()
    ws = conn.execute("SELECT * FROM workspaces WHERE id = ?", (workspace_id,)).fetchone()
    conn.close()
    if not ws:
        return {"error": "Workspace not found"}

    ws_d = dict(ws)
    base_price = float(ws_d.get("plan_price") or 0.0)
    tokens_used = int(ws_d.get("tokens_used") or 0)
    token_limit = int(ws_d.get("token_limit") or 500_000)
    overage_tokens = max(0, tokens_used - token_limit)
    overage_charge = round((overage_tokens / 1000.0) * OVERAGE_RATE_PER_1K_TOKENS, 2)
    estimated_compute = round((tokens_used / 1000.0) * 0.0002, 2)
    total = round(base_price + overage_charge + estimated_compute, 2)

    return {
        "workspace_id": workspace_id,
        "tier": ws_d.get("tier", "Pro"),
        "base_subscription_usd": round(base_price, 2),
        "tokens_used": tokens_used,
        "token_limit": token_limit,
        "overage_tokens": overage_tokens,
        "overage_charge_usd": overage_charge,
        "metered_compute_usd": estimated_compute,
        "total_due_usd": total,
    }


def generate_invoice(workspace_id: str = "ws_enterprise_1", status: str = "Paid") -> Dict[str, Any]:
    """Generate and persist a new billing invoice in SQLite."""
    bill = calculate_metered_bill(workspace_id)
    now = datetime.now(timezone.utc)
    inv_id = f"INV-{now.strftime('%Y-%m')}-{uuid.uuid4().hex[:4].upper()}"
    inv_date = now.strftime("%b %d, %Y")
    amount_str = f"${bill['total_due_usd']:.2f}"
    plan_tier = f"{bill['tier']} Tier"

    conn = get_db()
    conn.execute(
        """
        INSERT INTO invoices (id, workspace_id, invoice_date, amount, status, plan_tier)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (inv_id, workspace_id, inv_date, amount_str, status, plan_tier),
    )
    conn.commit()
    conn.close()

    return {
        "id": inv_id,
        "workspace_id": workspace_id,
        "invoice_date": inv_date,
        "amount": amount_str,
        "status": status,
        "plan_tier": plan_tier,
        "breakdown": bill,
    }


def export_invoices_csv(workspace_id: str = "ws_enterprise_1") -> str:
    """Export all workspace invoices as a CSV string."""
    conn = get_db()
    rows = conn.execute(
        "SELECT id, workspace_id, invoice_date, amount, status, plan_tier FROM invoices WHERE workspace_id = ? ORDER BY invoice_date DESC",
        (workspace_id,),
    ).fetchall()
    conn.close()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["invoice_id", "workspace_id", "invoice_date", "amount", "status", "plan_tier"])
    for r in rows:
        writer.writerow([r["id"], r["workspace_id"], r["invoice_date"], r["amount"], r["status"], r["plan_tier"]])
    return buf.getvalue()
