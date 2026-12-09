"""Unit and integration tests for knowledge graph entity and relationship extraction."""
from services.knowledge_graph import extract_entities


def test_extract_entities_identifies_acronyms_and_phrases():
    ents = extract_entities("SOC2 compliance and GDPR auditing power NexaAI Enterprise RAG pipelines.")
    assert "SOC2" in ents
    assert "GDPR" in ents
    assert "RAG" in ents


def test_knowledge_graph_endpoint_returns_nodes_and_edges(client):
    res = client.get("/api/knowledge/graph?limit=20")
    assert res.status_code == 200
    data = res.get_json()
    assert data["stats"]["documents"] >= 4
    assert data["stats"]["entities"] >= 3
    assert data["stats"]["edges"] >= 3
    assert any(n["kind"] == "document" for n in data["nodes"])
    assert any(n["kind"] == "entity" for n in data["nodes"])
