"""Unit and integration tests for document chunk inspection and extractive summaries."""


def test_document_detail_chunks_and_summary_endpoints(client):
    content = (
        "NexaAI Vector Engine supports dense embeddings and BM25 lexical matching. "
        "Chunking splits long enterprise reports into overlapping 120-token windows. "
        "Hybrid search merges both scores to produce cited answers. "
        "Security compliance requires strict role-based permissions."
    )
    created = client.post("/api/documents", json={"name": "Vector_Whitepaper.md", "type": "Markdown", "content": content})
    assert created.status_code == 201
    doc_id = created.get_json()["id"]

    detail = client.get(f"/api/documents/{doc_id}")
    assert detail.status_code == 200
    assert detail.get_json()["name"] == "Vector_Whitepaper.md"

    chunks_res = client.get(f"/api/documents/{doc_id}/chunks?include_vectors=true")
    assert chunks_res.status_code == 200
    chunks_data = chunks_res.get_json()
    assert chunks_data["count"] >= 1
    assert chunks_data["chunks"][0]["embedding_dims"] == 128
    assert len(chunks_data["chunks"][0]["embedding_preview"]) == 8

    sum_res = client.get(f"/api/documents/{doc_id}/summary?sentences=2")
    assert sum_res.status_code == 200
    sum_data = sum_res.get_json()
    assert sum_data["word_count"] > 20
    assert len(sum_data["keywords"]) >= 3
    assert len(sum_data["summary"]) > 10


def test_document_inspector_returns_404_for_missing_doc(client):
    assert client.get("/api/documents/doc_missing").status_code == 404
    assert client.get("/api/documents/doc_missing/chunks").status_code == 404
    assert client.get("/api/documents/doc_missing/summary").status_code == 404
