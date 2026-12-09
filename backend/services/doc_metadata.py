"""Document versioning and tag metadata management service."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional

from db import get_db
from services.chunker import persist_document_chunks
from services.embedder import embed_document_chunks
from utils.validators import sanitize_text


def normalize_tags(tags: Optional[Iterable[str]]) -> List[str]:
    """Normalize, deduplicate, and bound document tags."""
    if not tags:
        return []
    seen = set()
    cleaned: List[str] = []
    for raw in tags:
        tag = sanitize_text(str(raw), max_length=40).lower().replace(" ", "-")
        if tag and tag not in seen:
            seen.add(tag)
            cleaned.append(tag)
        if len(cleaned) >= 12:
            break
    return cleaned


def update_document_tags(doc_id: str, tags: Iterable[str]) -> Optional[List[str]]:
    """Persist normalized tags on a document."""
    cleaned = normalize_tags(tags)
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM documents WHERE id = ?", (doc_id,))
    if not cur.fetchone():
        conn.close()
        return None
    cur.execute("UPDATE documents SET tags_json = ? WHERE id = ?", (json.dumps(cleaned), doc_id))
    conn.commit()
    conn.close()
    return cleaned


def update_document_revision(
    doc_id: str,
    name: Optional[str] = None,
    content: Optional[str] = None,
    tags: Optional[Iterable[str]] = None,
) -> Optional[Dict[str, Any]]:
    """Update document metadata/content, increment version, and re-index chunks & embeddings."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None

    doc = dict(row)
    new_name = sanitize_text(name, max_length=180) if name is not None else doc["name"]
    new_content = str(content) if content is not None else (doc.get("content") or "")
    new_tags = normalize_tags(tags) if tags is not None else json.loads(doc.get("tags_json") or "[]")
    new_version = int(doc.get("version") or 1) + 1
    new_vectors = int(len(new_content) * 1.8) + 120
    now = datetime.now(timezone.utc).isoformat()

    cur.execute(
        """
        UPDATE documents
        SET name = ?, content = ?, tags_json = ?, version = ?, vectors_count = ?, created_at = ?
        WHERE id = ?
        """,
        (new_name, new_content, json.dumps(new_tags), new_version, new_vectors, now, doc_id),
    )
    conn.commit()
    conn.close()

    chunks = persist_document_chunks(doc_id, new_content)
    embed_document_chunks(doc_id)

    conn = get_db()
    conn.execute("UPDATE documents SET chunks_count = ? WHERE id = ?", (len(chunks), doc_id))
    conn.commit()
    conn.close()

    return {
        "id": doc_id,
        "name": new_name,
        "version": new_version,
        "tags": new_tags,
        "vectors_count": new_vectors,
        "chunks_count": len(chunks),
    }
