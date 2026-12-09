"""Integration tests for agent detail retrieval, updates, and cloning."""


def test_agent_get_patch_and_clone_endpoints(client):
    detail = client.get("/api/agents/agent_1")
    assert detail.status_code == 200
    assert detail.get_json()["name"] == "RAG Knowledge Copilot"

    patch = client.patch(
        "/api/agents/agent_1",
        json={"model": "Nexa Reasoner Ultra", "tools": ["Document Retrieval", "Safe Calculator"]},
    )
    assert patch.status_code == 200
    updated = patch.get_json()["agent"]
    assert updated["model"] == "Nexa Reasoner Ultra"
    assert "Safe Calculator" in updated["tools"]

    clone = client.post("/api/agents/agent_1/clone", json={"name": "RAG Copilot Staging"})
    assert clone.status_code == 201
    cloned = clone.get_json()["agent"]
    assert cloned["name"] == "RAG Copilot Staging"
    assert cloned["executions_count"] == 0
    assert cloned["id"] != "agent_1"

    assert client.get("/api/agents/agent_missing").status_code == 404
    assert client.post("/api/agents/agent_missing/clone").status_code == 404
