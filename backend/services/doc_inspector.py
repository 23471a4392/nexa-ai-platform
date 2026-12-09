"""Document chunk inspection, vector preview, and extractive summarization service."""
import json
import re
from collections import Counter
from typing import Any, Dict, List, Optional

from db import get_db
from services.retriever import ensure_all_documents_indexed

SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
WORD_RE = re.compile(r"[a-z0-9_]+", re.IGNORECASE)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "in", "is", "it", "of", "on", "or", "that", "the", "to", "was", "with",
}


def get_document_detail(document_id: str) -> Optional[Dict[str, Any]]:
    """Fetch a single document record by ID."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM documents WHERE id = ?", (document_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def get_document_chunks(document_id: str, include_vectors: bool = False) -> Optional[List[Dict[str, Any]]]:
    """List persisted chunks and optional vector previews for a document."""
    doc = get_document_detail(document_id)
    if not doc:
        return None
    ensure_all_documents_indexed()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, document_id, chunk_index, content, token_count, embedding_json, created_at
        FROM document_chunks
        WHERE document_id = ?
        ORDER BY chunk_index ASC
        """,
        (document_id,),
    )
    rows = cur.fetchall()
    conn.close()

    result: List[Dict[str, Any]] = []
    for row in rows:
        item: Dict[str, Any] = {
            "id": row["id"],
            "document_id": row["document_id"],
            "chunk_index": row["chunk_index"],
            "content": row["content"],
            "token_count": row["token_count"],
            "created_at": row["created_at"],
        }
        vec = json.loads(row["embedding_json"]) if row["embedding_json"] else []
        item["embedding_dims"] = len(vec)
        if include_vectors:
            item["embedding_preview"] = vec[:8]
        result.append(item)
    return result


def summarize_document(document_id: str, max_sentences: int = 3) -> Optional[Dict[str, Any]]:
    """Generate an extractive summary and top keywords for an indexed document."""
    doc = get_document_detail(document_id)
    if not doc:
        return None

    content = (doc.get("content") or "").strip()
    sentences = [s.strip() for s in SENTENCE_RE.split(content) if len(s.strip()) > 10]
    words = [w.lower() for w in WORD_RE.findall(content) if w.lower() not in STOP_WORDS and len(w) > 2]
    freq = Counter(words)
    top_keywords = [w for w, _ in freq.most_common(6)]

    if not sentences:
        summary_text = content[:240]
    elif len(sentences) <= max_sentences:
        summary_text = " ".join(sentences)
    else:
        scored = []
        for idx, sent in enumerate(sentences):
            s_words = [w.lower() for w in WORD_RE.findall(sent) if w.lower() not in STOP_WORDS]
            score = sum(freq.get(w, 0) for w in s_words) / max(1, len(s_words))
            if idx == 0:
                score *= 1.25  # Lead sentence boost
            scored.append((idx, score, sent))
        top_selected = sorted(scored, key=lambda x: x[1], reverse=True)[:max_sentences]
        top_selected.sort(key=lambda x: x[0])
        summary_text = " ".join(s for _, _, s in top_selected)

    return {
        "document_id": document_id,
        "name": doc["name"],
        "doc_type": doc["doc_type"],
        "word_count": len(WORD_RE.findall(content)),
        "sentence_count": len(sentences),
        "vectors_count": doc.get("vectors_count", 0),
        "chunks_count": doc.get("chunks_count", 0),
        "keywords": top_keywords,
        "summary": summary_text,
    }
