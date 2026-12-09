"""Health and core API smoke tests for NexaAI."""


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert "service" in data
    assert "database" in data


def test_dashboard_endpoint(client):
    res = client.get("/api/dashboard")
    assert res.status_code == 200
    data = res.get_json()
    assert "workspace" in data
    assert "metrics" in data
    assert "active_users" in data["metrics"]
    assert "tokens_used" in data["metrics"]
    assert "total_documents" in data["metrics"]


def test_create_and_list_chat(client):
    res = client.post("/api/chats", json={"title": "Test Chat"})
    assert res.status_code == 201
    data = res.get_json()
    assert data["status"] == "success"
    assert data["title"] == "Test Chat"
    assert "id" in data

    list_res = client.get("/api/chats")
    assert list_res.status_code == 200
    titles = [c["title"] for c in list_res.get_json()]
    assert "Test Chat" in titles


def test_create_document(client):
    res = client.post("/api/documents", json={"name": "Spec.pdf", "content": "Vector retrieval spec"})
    assert res.status_code == 201
    data = res.get_json()
    assert data["status"] == "success"
    assert data["name"] == "Spec.pdf"
    assert data["vectors_count"] > 0


def test_create_agent(client):
    res = client.post("/api/agents", json={"name": "Researcher", "model": "Nexa Reasoner"})
    assert res.status_code == 201
    data = res.get_json()
    assert data["status"] == "success"
    assert data["name"] == "Researcher"


def test_echo(client):
    res = client.post("/api/echo", json={"message": "hello"})
    assert res.status_code == 200
    data = res.get_json()
    assert "reply" in data
    assert data["input"] == "hello"
