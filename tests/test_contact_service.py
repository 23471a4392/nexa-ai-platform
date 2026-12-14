"""Tests for contact inquiries submission, validation, listing, and status updates."""


def test_submit_and_triage_contact_inquiry(client):
    res = client.post(
        "/api/contact",
        json={
            "name": "Priya Nair",
            "email": "priya@acme.example.com",
            "company": "Acme Corp",
            "topic": "Enterprise Demo",
            "message": "Interested in deploying NexaAI with private RAG.",
        },
    )
    assert res.status_code == 201
    inquiry = res.get_json()["inquiry"]
    assert inquiry["status"] == "New"
    assert inquiry["email"] == "priya@acme.example.com"

    list_res = client.get("/api/contact", headers={"X-User-Id": "u_admin"})
    assert list_res.status_code == 200
    assert any(item["id"] == inquiry["id"] for item in list_res.get_json()["inquiries"])

    patch_res = client.patch(
        f"/api/contact/{inquiry['id']}",
        headers={"X-User-Id": "u_admin"},
        json={"status": "Resolved"},
    )
    assert patch_res.status_code == 200
    assert patch_res.get_json()["inquiry"]["status"] == "Resolved"


def test_contact_validation_rejects_bad_email(client):
    res = client.post(
        "/api/contact",
        json={"name": "Alex", "email": "not-an-email", "message": "Hello"},
    )
    assert res.status_code == 422
