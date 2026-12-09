"""Deterministic hashed n-gram vector embedding engine and cosine similarity utilities."""
import hashlib
import json
import math
import re
from typing import List

from db import get_db

WORD_RE = re.compile(r"[a-z0-9_]+", re.IGNORECASE)
DEFAULT_DIMS = 128

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "has", "he", "in", "is", "it", "its", "of", "on", "that", "the",
    "to", "was", "were", "will", "with", "this", "these", "those",
}


def _tokenize(text: str) -> List[str]:
    words = [w.lower() for w in WORD_RE.findall(text or "")]
    return [w for w in words if w not in STOP_WORDS and len(w) > 1]


def _feature_hash(feature: str, dims: int) -> int:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big") % dims


def embed_text(text: str, dims: int = DEFAULT_DIMS) -> List[float]:
    """Compute an L2-normalized dense vector embedding using hashed unigrams, bigrams, and char trigrams."""
    if dims <= 0:
        raise ValueError("dims must be positive")
    vec = [0.0] * dims
    tokens = _tokenize(text)
    if not tokens:
        return vec

    for tok in tokens:
        vec[_feature_hash(f"w:{tok}", dims)] += 2.0
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                trigram = tok[i : i + 3]
                vec[_feature_hash(f"c:{trigram}", dims)] += 0.5

    for i in range(len(tokens) - 1):
        bigram = f"{tokens[i]}_{tokens[i + 1]}"
        vec[_feature_hash(f"b:{bigram}", dims)] += 1.5

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0.0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


def embed_document_chunks(document_id: str, dims: int = DEFAULT_DIMS) -> int:
    """Compute and store JSON embeddings for all chunks belonging to a document."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, content FROM document_chunks WHERE document_id = ?", (document_id,))
    rows = cur.fetchall()
    updated = 0
    for row in rows:
        vec = embed_text(row["content"], dims=dims)
        cur.execute(
            "UPDATE document_chunks SET embedding_json = ? WHERE id = ?",
            (json.dumps(vec), row["id"]),
        )
        updated += 1
    conn.commit()
    conn.close()
    return updated
