"""Integration tests for chat renaming, pinning, transcript export, and search."""
import json


def test_chat_rename_pin_export_and_search(client):
    c1 = client.post("/api/chats", json={"title": "Initial Title"}).get_json()["id"]
    c2 = client.post("/api/chats", json={"title": "Second Chat"}).get_json()["id"]

    # Pin and rename c1 so it appears first
    patched = client.patch(f"/api/chats/{c1}", json={"title": "Architecture Deep Dive", "pinned": True})
    assert patched.status_code == 200
    assert patched.get_json()["chat"]["pinned"] is True
    assert patched.get_json()["chat"]["title"] == "Architecture Deep Dive"

    listed = client.get("/api/chats").get_json()
    assert listed[0]["id"] == c1

    # Add message and search
    client.post(f"/api/chats/{c2}/messages", json={"text": "Reviewing Kubernetes ingress telemetry"})
    search = client.get("/api/chats/search?q=Kubernetes")
    assert search.status_code == 200
    assert search.get_json()["count"] >= 1

    # Export Markdown and JSON
    md_res = client.get(f"/api/chats/{c1}/export?format=markdown")
    assert md_res.status_code == 200
    assert "# Architecture Deep Dive" in md_res.data.decode("utf-8")

    js_res = client.get(f"/api/chats/{c1}/export?format=json")
    assert js_res.status_code == 200
    assert json.loads(js_res.data.decode("utf-8"))["chat"]["id"] == c1
