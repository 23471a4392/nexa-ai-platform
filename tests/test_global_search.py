"""Tests for unified spotlight search API across documents, agents, prompts, chats, and tasks."""


def test_unified_search_across_seeded_entities(client):
    res = client.get("/api/search?q=Nexa")
    assert res.status_code == 200
    data = res.get_json()
    assert data["query"] == "Nexa"
    assert isinstance(data["results"], list)


def test_unified_search_filters_and_ranks_new_records(client):
    doc_res = client.post(
        "/api/documents",
        json={"name": "Quantum RAG Whitepaper", "doc_type": "PDF", "content": "Quantum retrieval benchmark."},
    )
    assert doc_res.status_code in (200, 201)

    res = client.get("/api/search?q=Quantum&types=documents")
    assert res.status_code == 200
    data = res.get_json()
    assert data["total"] >= 1
    assert all(item["kind"] == "documents" for item in data["results"])
    assert data["results"][0]["tab"] == "documents"


def test_unified_search_rejects_empty_query(client):
    res = client.get("/api/search?q=")
    assert res.status_code == 422
