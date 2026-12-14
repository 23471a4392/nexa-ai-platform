"""Tests for dynamic OpenAPI 3.0.3 specification and interactive docs endpoint."""


def test_openapi_spec_covers_core_routes(client):
    res = client.get("/api/openapi.json")
    assert res.status_code == 200
    spec = res.get_json()
    assert spec["openapi"] == "3.0.3"
    assert "/api/health" in spec["paths"]
    assert "/api/documents/search" in spec["paths"]
    assert "/api/agents/{agent_id}/run" in spec["paths"]
    assert "BearerAuth" in spec["components"]["securitySchemes"]


def test_swagger_docs_html_endpoint(client):
    res = client.get("/api/docs")
    assert res.status_code == 200
    assert "text/html" in res.content_type
    assert "/api/openapi.json" in res.get_data(as_text=True)
