"""Unit and integration tests for API key hashing, expiry, and scope enforcement."""
from db import get_db
from services.apikey_service import hash_api_key, scope_allows, verify_api_key


def test_api_key_stored_hashed_and_verified_by_scope(client):
    res = client.post(
        "/api/keys",
        json={"name": "CI Reader Key", "env": "Staging", "scope": "Read & Index Only", "expires_in_days": 30},
    )
    assert res.status_code == 201
    data = res.get_json()
    raw_key = data["key"]
    assert raw_key.startswith("nx_test_")
    assert data["expires_at"] is not None

    # Verify raw secret is NOT stored in plaintext in SQLite
    conn = get_db()
    row = conn.execute("SELECT key_value, key_hash FROM api_keys WHERE id = ?", (data["id"],)).fetchone()
    conn.close()
    assert row["key_value"] != raw_key
    assert row["key_hash"] == hash_api_key(raw_key)

    # Scope checks
    v_read = client.post("/api/keys/verify", json={"key": raw_key, "capability": "read"})
    assert v_read.status_code == 200
    assert v_read.get_json()["valid"] is True

    v_admin = client.post("/api/keys/verify", json={"key": raw_key, "capability": "admin"})
    assert v_admin.status_code == 401
    assert v_admin.get_json()["valid"] is False


def test_api_key_roll_invalidates_old_key_and_expiry_blocks(client):
    res = client.post("/api/keys", json={"name": "Rolling Key", "env": "Production", "scope": "Full Access"})
    key_id = res.get_json()["id"]
    old_raw = res.get_json()["key"]

    roll = client.post(f"/api/keys/{key_id}/roll")
    assert roll.status_code == 200
    new_raw = roll.get_json()["key"]
    assert new_raw != old_raw
    assert verify_api_key(old_raw) is None
    assert verify_api_key(new_raw) is not None

    # Force expiry
    conn = get_db()
    conn.execute("UPDATE api_keys SET expires_at = '2020-01-01T00:00:00+00:00' WHERE id = ?", (key_id,))
    conn.commit()
    conn.close()
    assert verify_api_key(new_raw) is None


def test_scope_capabilities_matrix():
    assert scope_allows("Full Access", "admin") is True
    assert scope_allows("Inference Only", "inference") is True
    assert scope_allows("Inference Only", "write") is False
    assert scope_allows("Read Only", "read") is True
