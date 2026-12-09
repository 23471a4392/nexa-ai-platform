"""Unit and integration tests for RBAC permissions matrix and endpoint enforcement."""
from services.rbac_service import get_role_permissions, has_permission


def test_role_permission_matrix():
    assert has_permission("admin", "billing:manage") is True
    assert has_permission("admin", "system:admin") is True
    assert has_permission("engineer", "agents:write") is True
    assert has_permission("engineer", "billing:manage") is False
    assert has_permission("knowledge_manager", "documents:delete") is True
    assert has_permission("operator", "tasks:assign") is True
    assert has_permission("member", "documents:read") is True
    assert has_permission("member", "documents:delete") is False
    assert "agents:read" in get_role_permissions("member")


def test_rbac_permissions_endpoint_and_403_enforcement(client):
    login = client.post("/api/auth/login", json={"email": "member@nexa.ai", "password": "member123"})
    token = login.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    perm_res = client.get("/api/rbac/permissions", headers=headers)
    assert perm_res.status_code == 200
    data = perm_res.get_json()
    assert data["role"] == "member"
    assert "documents:read" in data["permissions"]
    assert "matrix" in data and "admin" in data["matrix"]

    # Member cannot change workspace billing plan
    plan_res = client.post("/api/billing/plan", json={"tier": "Enterprise"}, headers=headers)
    assert plan_res.status_code == 403
    assert plan_res.get_json()["code"] == "forbidden"

    # Member cannot delete documents
    del_res = client.delete("/api/documents/doc_1", headers=headers)
    assert del_res.status_code == 403
    assert del_res.get_json()["code"] == "forbidden"
