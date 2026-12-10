"""Integration tests for persistent workspace settings and validation."""


def test_workspace_settings_get_put_and_rbac(client):
    res = client.get("/api/settings")
    assert res.status_code == 200
    assert res.get_json()["settings"]["retention_days"] == 90

    # Member cannot modify workspace settings
    mem = client.post("/api/auth/login", json={"email": "member@nexa.ai", "password": "member123"})
    mem_headers = {"Authorization": f"Bearer {mem.get_json()['token']}"}
    assert client.put("/api/settings", json={"retention_days": 30}, headers=mem_headers).status_code == 403

    # Admin updates settings and validates bounds
    adm = client.post("/api/auth/login", json={"email": "admin@nexa.ai", "password": "admin123"})
    adm_headers = {"Authorization": f"Bearer {adm.get_json()['token']}"}
    assert client.put("/api/settings", json={"rag_top_k": 999}, headers=adm_headers).status_code == 422

    upd = client.put(
        "/api/settings",
        json={"workspace_name": "NexaAI Production", "retention_days": 180, "rag_top_k": 8},
        headers=adm_headers,
    )
    assert upd.status_code == 200
    assert upd.get_json()["settings"]["retention_days"] == 180
    assert upd.get_json()["settings"]["rag_top_k"] == 8
    assert client.get("/api/workspace").get_json()["name"] == "NexaAI Production"
