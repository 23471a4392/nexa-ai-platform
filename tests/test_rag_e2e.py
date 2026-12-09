"""End-to-end integration tests across the complete RAG & Document Intelligence pipeline."""
import io


def test_full_rag_lifecycle_from_upload_to_cited_chat(client):
    # Login as Knowledge Manager for document lifecycle
    km_login = client.post("/api/auth/login", json={"email": "knowledge@nexa.ai", "password": "knowledge123"})
    assert km_login.status_code == 200
    km_headers = {"Authorization": f"Bearer {km_login.get_json()['token']}"}

    # 1. Multipart upload of a JSON specification
    spec_bytes = io.BytesIO(
        b'{"system": "AuroraMesh", "protocol": "gRPC-TLS-1.3", "sla_ms": 12, "owner": "Platform Reliability"}'
    )
    up_res = client.post(
        "/api/documents/upload",
        data={"file": (spec_bytes, "aurora_mesh_spec.json")},
        content_type="multipart/form-data",
        headers=km_headers,
    )
    assert up_res.status_code == 201
    doc_id = up_res.get_json()["id"]

    # 2. Tag, revise, inspect chunks, and generate extractive summary
    tag_res = client.put(f"/api/documents/{doc_id}/tags", json={"tags": ["AuroraMesh", "Networking"]}, headers=km_headers)
    assert tag_res.status_code == 200
    assert tag_res.get_json()["tags"] == ["auroramesh", "networking"]

    patch_res = client.patch(
        f"/api/documents/{doc_id}",
        json={"content": "AuroraMesh uses gRPC-TLS-1.3 transport with a strict 12ms SLA across regional clusters."},
        headers=km_headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.get_json()["version"] == 2

    chunks_res = client.get(f"/api/documents/{doc_id}/chunks?include_vectors=true", headers=km_headers)
    assert chunks_res.status_code == 200
    assert chunks_res.get_json()["count"] >= 1

    summary_res = client.get(f"/api/documents/{doc_id}/summary", headers=km_headers)
    assert summary_res.status_code == 200
    assert "auroramesh" in summary_res.get_json()["summary"].lower()

    # 3. Knowledge graph includes AuroraMesh entities
    graph_res = client.get("/api/knowledge/graph", headers=km_headers)
    assert graph_res.status_code == 200
    assert any(n["label"] == "AuroraMesh" for n in graph_res.get_json()["nodes"])

    # 4. Hybrid search + cache hit + grounded chat citation
    search_1 = client.get("/api/documents/search?q=AuroraMesh+gRPC-TLS-1.3+SLA", headers=km_headers)
    assert search_1.status_code == 200
    assert search_1.get_json()["results"][0]["document_id"] == doc_id

    chat = client.post("/api/chats", json={"title": "AuroraMesh Review"}, headers=km_headers)
    chat_id = chat.get_json()["id"]
    msg = client.post(
        f"/api/chats/{chat_id}/messages",
        json={"text": "What transport protocol and SLA does AuroraMesh use?"},
        headers=km_headers,
    )
    assert msg.status_code == 200
    assert msg.get_json()["grounded"] is True
    assert "[aurora_mesh_spec.json#chunk-" in msg.get_json()["ai_message"]["text"]

    # 5. Cleanup by Knowledge Manager succeeds
    del_res = client.delete(f"/api/documents/{doc_id}", headers=km_headers)
    assert del_res.status_code == 200
