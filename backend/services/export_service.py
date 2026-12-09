"""Knowledge base export service supporting CSV and JSON with formula-injection protection."""
import csv
import io
import json
from datetime import datetime, timezone
from typing import Optional, Tuple

from db import get_db


def _safe_csv_cell(value: object) -> str:
    text = str(value if value is not None else "")
    if text and text[0] in ("=", "+", "-", "@"):
        return f"'{text}"
    return text


def export_documents(fmt: str = "json", doc_type: Optional[str] = None) -> Tuple[str, str, str]:
    """Export workspace documents as CSV or JSON. Returns (content, mimetype, filename)."""
    fmt_norm = (fmt or "json").strip().lower()
    if fmt_norm not in ("json", "csv"):
        raise ValueError("Unsupported export format. Expected 'json' or 'csv'.")

    conn = get_db()
    cur = conn.cursor()
    query = "SELECT id, name, doc_type, size_bytes, vectors_count, chunks_count, status, version, tags_json, created_at FROM documents"
    params = []
    if doc_type and doc_type.lower() != "all":
        query += " WHERE LOWER(doc_type) = ?"
        params.append(doc_type.lower())
    query += " ORDER BY created_at DESC"
    cur.execute(query, params)
    rows = []
    for r in cur.fetchall():
        d = dict(r)
        d["tags"] = json.loads(d.pop("tags_json", None) or "[]")
        d["version"] = d.get("version") or 1
        rows.append(d)
    conn.close()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    if fmt_norm == "json":
        payload = json.dumps(
            {
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "count": len(rows),
                "documents": rows,
            },
            indent=2,
        )
        return payload, "application/json", f"nexa_documents_{stamp}.json"

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "name", "doc_type", "size_bytes", "vectors_count", "chunks_count", "status", "version", "tags", "created_at"])
    for r in rows:
        writer.writerow([
            _safe_csv_cell(r["id"]),
            _safe_csv_cell(r["name"]),
            _safe_csv_cell(r["doc_type"]),
            _safe_csv_cell(r["size_bytes"]),
            r["vectors_count"],
            r["chunks_count"],
            _safe_csv_cell(r["status"]),
            r["version"],
            _safe_csv_cell(";".join(r["tags"])),
            _safe_csv_cell(r["created_at"]),
        ])
    return buf.getvalue(), "text/csv; charset=utf-8", f"nexa_documents_{stamp}.csv"
