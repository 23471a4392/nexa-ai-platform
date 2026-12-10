"""A/B model and prompt experiment tracking service with deterministic traffic splitting."""
import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from utils.validators import sanitize_text


def _enrich_experiment(row: Dict[str, Any]) -> Dict[str, Any]:
    imp_a = max(0, int(row["impressions_a"]))
    imp_b = max(0, int(row["impressions_b"]))
    rate_a = round((row["wins_a"] / imp_a) * 100.0, 2) if imp_a > 0 else 0.0
    rate_b = round((row["wins_b"] / imp_b) * 100.0, 2) if imp_b > 0 else 0.0
    leader = "tie"
    if rate_a > rate_b:
        leader = "A"
    elif rate_b > rate_a:
        leader = "B"
    return {**row, "conversion_rate_a": rate_a, "conversion_rate_b": rate_b, "leader": leader}


def create_experiment(name: str, variant_a: str, variant_b: str, split_pct: int = 50) -> Dict[str, Any]:
    clean_name = sanitize_text(name, max_length=120) or "Untitled Experiment"
    va = sanitize_text(variant_a, max_length=120) or "Control"
    vb = sanitize_text(variant_b, max_length=120) or "Treatment"
    pct = max(1, min(99, int(split_pct)))
    exp_id = f"exp_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    conn.execute(
        """
        INSERT INTO experiments (id, name, variant_a, variant_b, split_pct, impressions_a, impressions_b, wins_a, wins_b, status, created_at)
        VALUES (?, ?, ?, ?, ?, 0, 0, 0, 0, 'Running', ?)
        """,
        (exp_id, clean_name, va, vb, pct, now),
    )
    row = dict(conn.execute("SELECT * FROM experiments WHERE id = ?", (exp_id,)).fetchone())
    conn.commit()
    conn.close()
    return _enrich_experiment(row)


def list_experiments() -> List[Dict[str, Any]]:
    conn = get_db()
    rows = conn.execute("SELECT * FROM experiments ORDER BY created_at DESC").fetchall()
    conn.close()
    return [_enrich_experiment(dict(r)) for r in rows]


def assign_experiment_variant(exp_id: str, subject_id: str) -> Optional[Dict[str, Any]]:
    """Deterministically assign subject_id to Variant A or B and increment impression."""
    conn = get_db()
    row = conn.execute("SELECT * FROM experiments WHERE id = ?", (exp_id,)).fetchone()
    if not row:
        conn.close()
        return None

    bucket = int(hashlib.sha256(f"{exp_id}:{subject_id}".encode("utf-8")).hexdigest()[:8], 16) % 100
    is_a = bucket < int(row["split_pct"])
    col = "impressions_a" if is_a else "impressions_b"
    conn.execute(f"UPDATE experiments SET {col} = {col} + 1 WHERE id = ?", (exp_id,))
    conn.commit()
    conn.close()
    return {
        "experiment_id": exp_id,
        "subject_id": subject_id,
        "assigned_variant": "A" if is_a else "B",
        "variant_label": row["variant_a"] if is_a else row["variant_b"],
    }


def record_experiment_conversion(exp_id: str, variant: str) -> Optional[Dict[str, Any]]:
    v = (variant or "").strip().upper()
    if v not in ("A", "B"):
        raise ValueError("variant must be 'A' or 'B'")
    conn = get_db()
    row = conn.execute("SELECT * FROM experiments WHERE id = ?", (exp_id,)).fetchone()
    if not row:
        conn.close()
        return None
    col = "wins_a" if v == "A" else "wins_b"
    conn.execute(f"UPDATE experiments SET {col} = {col} + 1 WHERE id = ?", (exp_id,))
    conn.commit()
    updated = dict(conn.execute("SELECT * FROM experiments WHERE id = ?", (exp_id,)).fetchone())
    conn.close()
    return _enrich_experiment(updated)
