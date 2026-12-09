"""Unit and integration tests for document versioning and tag metadata."""
from services.doc_metadata import normalize_tags


def test_normalize_tags_deduplicates_and_cleans():
    tags = normalize_tags(["SOC2", "soc2", "Enterprise AI", "  ", "rag"])
    assert tags == ["soc2", "enterprise-ai", "rag"]


def test_document_tags_filtering_and_version_bump(client):
    res = client.post(
        "/api/documents",
        json={
            "name": "Policy_v1.md",
            "type": "Markdown",
            "content": "Initial compliance rules.",
            "tags": ["Compliance", "Security"],
        },
    )
    assert res.status_code == 201
    doc_id = res.get_json()["id"]

    filtered = client.get("/api/documents?tag=compliance")
    assert filtered.status_code == 200
    assert any(d["id"] == doc_id for d in filtered.get_json())

    put_tags = client.put(f"/api/documents/{doc_id}/tags", json={"tags": ["SOC2", "Audit"]})
    assert put_tags.status_code == 200
    assert put_tags.get_json()["tags"] == ["soc2", "audit"]

    patch = client.patch(
        f"/api/documents/{doc_id}",
        json={"name": "Policy_v2.md", "content": "Updated compliance rules with annual penetration testing."},
    )
    assert patch.status_code == 200
    patched = patch.get_json()
    assert patched["version"] == 2
    assert patched["name"] == "Policy_v2.md"
    assert patched["chunks_count"] >= 1
