"""Unit and integration tests for vector embedding engine and /api/embeddings."""
import json
import math
from db import get_db
from services.embedder import cosine_similarity, embed_text


def test_embed_text_normalization_and_semantic_similarity():
    v1 = embed_text("Enterprise RAG vector search and document chunking pipeline")
    v2 = embed_text("RAG pipeline document chunking with vector search")
    v3 = embed_text("Chocolate cake baking recipe with vanilla frosting")

    norm = math.sqrt(sum(x * x for x in v1))
    assert abs(norm - 1.0) < 1e-3
    assert cosine_similarity(v1, v2) > cosine_similarity(v1, v3)
    assert cosine_similarity([], v1) == 0.0


def test_embeddings_endpoint_and_chunk_embeddings_persisted(client):
    emb_res = client.post("/api/embeddings", json={"input": ["Hello NexaAI", "Vector indexing"], "dims": 64})
    assert emb_res.status_code == 200
    payload = emb_res.get_json()
    assert payload["dims"] == 64
    assert len(payload["data"]) == 2
    assert len(payload["data"][0]["embedding"]) == 64

    doc_res = client.post(
        "/api/documents",
        json={"name": "Embed_Test.md", "content": "Vector embeddings enable accurate semantic search retrieval."},
    )
    assert doc_res.status_code == 201
    doc_id = doc_res.get_json()["id"]

    conn = get_db()
    rows = conn.execute("SELECT embedding_json FROM document_chunks WHERE document_id = ?", (doc_id,)).fetchall()
    conn.close()
    assert len(rows) >= 1
    vec = json.loads(rows[0]["embedding_json"])
    assert len(vec) == 128
