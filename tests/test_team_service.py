"""Integration tests for team role management, deactivation, and profile updates."""


def test_team_role_updates_profile_and_deactivation(client):
    # Register a fresh disposable user to test role update & deactivation safely
    reg = client.post(
        "/api/auth/register",
        json={"name": "Alex Mercer", "email": "alex.mercer@nexa.ai", "password": "password123", "role": "member"},
    )
    assert reg.status_code == 201
    uid = reg.get_json()["user"]["id"]
    user_token = reg.get_json()["token"]

    # User updates own profile
    prof = client.put(
        "/api/users/me/profile",
        json={"name": "Alex K. Mercer", "role_title": "Lead Analyst"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert prof.status_code == 200
    assert prof.get_json()["user"]["initials"] == "AK"
    assert prof.get_json()["user"]["role_title"] == "Lead Analyst"

    # Member cannot change roles (403)
    assert client.patch(f"/api/users/{uid}/role", json={"role": "admin"}, headers={"Authorization": f"Bearer {user_token}"}).status_code == 403

    # Admin updates role and deactivates user
    adm = client.post("/api/auth/login", json={"email": "admin@nexa.ai", "password": "admin123"})
    adm_headers = {"Authorization": f"Bearer {adm.get_json()['token']}"}

    role_res = client.patch(f"/api/users/{uid}/role", json={"role": "engineer"}, headers=adm_headers)
    assert role_res.status_code == 200
    assert role_res.get_json()["user"]["role"] == "engineer"

    # Cannot self-deactivate
    assert client.post("/api/users/u_admin/deactivate", headers=adm_headers).status_code == 400

    # Deactivate disposable user revokes token and blocks login
    deact = client.post(f"/api/users/{uid}/deactivate", headers=adm_headers)
    assert deact.status_code == 200
    assert deact.get_json()["user"]["is_active"] is False
    assert client.post("/api/auth/login", json={"email": "alex.mercer@nexa.ai", "password": "password123"}).status_code == 403
