"""Unit and integration tests for workspace JSON backup snapshot and checksum verification."""
from services.backup_service import verify_snapshot_checksum


def test_admin_backup_snapshot_omits_secrets_and_verifies_checksum(client):
    mem = client.post("/api/auth/login", json={"email": "member@nexa.ai", "password": "member123"})
    mem_headers = {"Authorization": f"Bearer {mem.get_json()['token']}"}
    assert client.get("/api/admin/backup", headers=mem_headers).status_code == 403

    adm = client.post("/api/auth/login", json={"email": "admin@nexa.ai", "password": "admin123"})
    adm_headers = {"Authorization": f"Bearer {adm.get_json()['token']}"}

    snap = client.get("/api/admin/backup", headers=adm_headers)
    assert snap.status_code == 200
    data = snap.get_json()
    assert len(data["checksum_sha256"]) == 64
    assert all("password_hash" not in u for u in data["data"]["users"])
    assert verify_snapshot_checksum(data) is True

    ver_ok = client.post("/api/admin/backup/verify", json=data, headers=adm_headers)
    assert ver_ok.status_code == 200
    assert ver_ok.get_json()["valid"] is True

    # Tamper data
    data["data"]["users"][0]["role"] = "super_tampered"
    assert verify_snapshot_checksum(data) is False
    ver_bad = client.post("/api/admin/backup/verify", json=data, headers=adm_headers)
    assert ver_bad.get_json()["valid"] is False
