"""Unit and integration tests for semantic text chunking and chunk persistence."""
import pytest
from db import get_db
from services.chunker import chunk_text, estimate_tokens


def test_chunk_text_with_overlap_and_validation():
    assert chunk_text("   ") == []
    assert estimate_tokens("Hello, NexaAI world!") >= 3

    words = " ".join([f"token{i}" for i in range(50)])
    chunks = chunk_text(words, chunk_size=20, overlap=5)
    assert len(chunks) == 3
    assert chunks[0]["chunk_index"] == 0
    assert chunks[1]["content"].startswith("token15")

    with pytest.raises(ValueError):
        chunk_text(words, chunk_size=10, overlap=10)


def test_document_creation_persists_chunks(client):
    long_text = " ".join([f"Enterprise RAG pipeline sentence number {i}." for i in range(45)])
    res = client.post("/api/documents", json={"name": "RAG_Guide.md", "type": "Markdown", "content": long_text})
    assert res.status_code == 201
    data = res.get_json()
    assert data["chunks_count"] >= 2

    conn = get_db()
    rows = conn.execute("SELECT * FROM document_chunks WHERE document_id = ? ORDER BY chunk_index", (data["id"],)).fetchall()
    conn.close()
    assert len(rows) == data["chunks_count"]

    reindex = client.post(f"/api/documents/{data['id']}/reindex")
    assert reindex.status_code == 200
    assert reindex.get_json()["chunks_count"] == data["chunks_count"]
