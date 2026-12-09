"""Token-aware semantic text chunker with sliding overlap for RAG document indexing."""
import re
import uuid
from datetime import datetime, timezone
from typing import Dict, List

from db import get_db

TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n{2,}")


def estimate_tokens(text: str) -> int:
    """Estimate token count deterministically without external network dependencies."""
    if not text:
        return 0
    return len(TOKEN_RE.findall(text))


def chunk_text(text: str, chunk_size: int = 120, overlap: int = 24) -> List[Dict[str, object]]:
    """Split text into overlapping token-bounded chunks preserving sentence boundaries where possible."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")

    cleaned = (text or "").strip()
    if not cleaned:
        return []

    sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(cleaned) if s.strip()]
    words_stream: List[str] = []
    for sent in sentences:
        words_stream.extend(sent.split())

    if not words_stream:
        return []

    step = chunk_size - overlap
    chunks: List[Dict[str, object]] = []
    idx = 0
    chunk_idx = 0
    while idx < len(words_stream):
        window = words_stream[idx : idx + chunk_size]
        chunk_str = " ".join(window).strip()
        chunks.append({
            "chunk_index": chunk_idx,
            "content": chunk_str,
            "token_count": estimate_tokens(chunk_str),
            "word_count": len(window),
        })
        if idx + chunk_size >= len(words_stream):
            break
        idx += step
        chunk_idx += 1

    return chunks


def persist_document_chunks(
    document_id: str,
    text: str,
    chunk_size: int = 120,
    overlap: int = 24,
) -> List[Dict[str, object]]:
    """Generate and persist document chunks into SQLite document_chunks table."""
    chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM document_chunks WHERE document_id = ?", (document_id,))
    persisted: List[Dict[str, object]] = []
    for ch in chunks:
        chunk_id = f"chk_{uuid.uuid4().hex[:10]}"
        cur.execute(
            """
            INSERT INTO document_chunks (id, document_id, chunk_index, content, token_count, embedding_json, created_at)
            VALUES (?, ?, ?, ?, ?, NULL, ?)
            """,
            (chunk_id, document_id, ch["chunk_index"], ch["content"], ch["token_count"], now),
        )
        persisted.append({
            "id": chunk_id,
            "document_id": document_id,
            "chunk_index": ch["chunk_index"],
            "content": ch["content"],
            "token_count": ch["token_count"],
            "created_at": now,
        })
    conn.commit()
    conn.close()
    return persisted
