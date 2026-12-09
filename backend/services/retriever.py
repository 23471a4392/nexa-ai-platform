"""Hybrid BM25 lexical + dense cosine semantic retriever with grounded citations."""
import json
import math
import re
from collections import Counter
from typing import Any, Dict, List, Optional

from db import get_db
from services.chunker import persist_document_chunks
from services.embedder import cosine_similarity, embed_document_chunks, embed_text

TOKEN_RE = re.compile(r"[a-z0-9_]+", re.IGNORECASE)


def _terms(text: str) -> List[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "") if len(t) > 1]


def ensure_all_documents_indexed() -> int:
    """Ensure every document in SQLite has persisted chunks and embeddings."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT d.id, d.content
        FROM documents d
        WHERE NOT EXISTS (
            SELECT 1 FROM document_chunks c WHERE c.document_id = d.id
        )
        """
    )
    missing = cur.fetchall()
    conn.close()

    indexed = 0
    for row in missing:
        content = row["content"] or ""
        if content.strip():
            persist_document_chunks(row["id"], content)
            embed_document_chunks(row["id"])
            indexed += 1
    return indexed


def compute_bm25_scores(query_terms: List[str], corpus_docs: List[List[str]], k1: float = 1.5, b: float = 0.75) -> List[float]:
    """Compute normalized BM25 scores for each tokenized document in corpus_docs."""
    n_docs = len(corpus_docs)
    if n_docs == 0 or not query_terms:
        return [0.0] * n_docs

    avgdl = sum(len(d) for d in corpus_docs) / max(1, n_docs)
    df: Counter = Counter()
    for doc_tokens in corpus_docs:
        for term in set(doc_tokens):
            df[term] += 1

    raw_scores: List[float] = []
    for doc_tokens in corpus_docs:
        dl = len(doc_tokens)
        tf_map = Counter(doc_tokens)
        score = 0.0
        for q in query_terms:
            tf = tf_map.get(q, 0)
            if tf == 0:
                continue
            doc_freq = df.get(q, 0)
            idf = math.log((n_docs - doc_freq + 0.5) / (doc_freq + 0.5) + 1.0)
            denom = tf + k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
            score += idf * ((tf * (k1 + 1.0)) / max(1e-9, denom))
        raw_scores.append(score)

    max_score = max(raw_scores) if raw_scores else 0.0
    if max_score <= 0.0:
        return [0.0] * n_docs
    return [round(s / max_score, 6) for s in raw_scores]


def hybrid_search(
    query: str,
    top_k: int = 5,
    doc_type: Optional[str] = None,
    alpha: float = 0.6,
) -> List[Dict[str, Any]]:
    """Run hybrid semantic + BM25 search across indexed document chunks and return cited results."""
    cleaned_query = (query or "").strip()
    if not cleaned_query:
        return []

    ensure_all_documents_indexed()
    alpha = max(0.0, min(1.0, float(alpha)))
    top_k = max(1, min(50, int(top_k)))

    conn = get_db()
    cur = conn.cursor()
    sql = """
        SELECT c.id AS chunk_id, c.document_id, c.chunk_index, c.content, c.token_count, c.embedding_json,
               d.name AS document_name, d.doc_type
        FROM document_chunks c
        JOIN documents d ON d.id = c.document_id
        WHERE 1=1
    """
    params: List[Any] = []
    if doc_type and doc_type.lower() != "all":
        sql += " AND LOWER(d.doc_type) = ?"
        params.append(doc_type.lower())

    cur.execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()

    if not rows:
        return []

    query_vec = embed_text(cleaned_query)
    query_terms = _terms(cleaned_query)
    corpus_tokens = [_terms(f"{r['document_name']} {r['content']}") for r in rows]
    bm25_scores = compute_bm25_scores(query_terms, corpus_tokens)

    scored: List[Dict[str, Any]] = []
    for row, lex_score in zip(rows, bm25_scores):
        vec = json.loads(row["embedding_json"]) if row.get("embedding_json") else embed_text(row["content"])
        sem_score = max(0.0, cosine_similarity(query_vec, vec))
        combined = round(alpha * sem_score + (1.0 - alpha) * lex_score, 4)
        snippet = row["content"][:280] + ("..." if len(row["content"]) > 280 else "")
        scored.append({
            "chunk_id": row["chunk_id"],
            "document_id": row["document_id"],
            "document_name": row["document_name"],
            "doc_type": row["doc_type"],
            "chunk_index": row["chunk_index"],
            "snippet": snippet,
            "score": combined,
            "semantic_score": round(sem_score, 4),
            "lexical_score": round(lex_score, 4),
            "citation": f"[{row['document_name']}#chunk-{row['chunk_index']}]",
        })

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]
