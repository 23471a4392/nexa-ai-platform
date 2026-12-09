"""Unit and integration tests for PBKDF2 password hashing and legacy hash migration."""
import hashlib
from db import get_db, hash_password, verify_password, needs_rehash, LEGACY_SALT


def test_pbkdf2_hash_uniqueness_and_verification():
    h1 = hash_password("SecretPass!2026")
    h2 = hash_password("SecretPass!2026")
    assert h1 != h2
    assert h1.startswith("pbkdf2_sha256$200000$")
    assert verify_password("SecretPass!2026", h1) is True
    assert verify_password("WrongPass", h1) is False
    assert needs_rehash(h1) is False


def test_legacy_hash_compatibility_and_rehash_flag():
    legacy = hashlib.sha256(("admin123" + LEGACY_SALT).encode("utf-8")).hexdigest()
    assert verify_password("admin123", legacy) is True
    assert verify_password("wrong", legacy) is False
    assert needs_rehash(legacy) is True


def test_login_transparently_migrates_legacy_hash(client):
    conn = get_db()
    cur = conn.cursor()
    legacy = hashlib.sha256(("migrate123" + LEGACY_SALT).encode("utf-8")).hexdigest()
    cur.execute(
        """
        INSERT OR REPLACE INTO users (id, email, password_hash, name, role, role_title, initials, avatar_photo, workspace_id, created_at)
        VALUES ('u_legacy', 'legacy@nexa.ai', ?, 'Legacy User', 'member', 'Analyst', 'LU', '', 'ws_enterprise_1', '2026-01-01T00:00:00Z')
        """,
        (legacy,),
    )
    conn.commit()
    conn.close()

    res = client.post("/api/auth/login", json={"email": "legacy@nexa.ai", "password": "migrate123"})
    assert res.status_code == 200
    assert "token" in res.get_json()

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT password_hash FROM users WHERE id = 'u_legacy'")
    new_hash = cur.fetchone()["password_hash"]
    conn.close()
    assert new_hash.startswith("pbkdf2_sha256$200000$")
    assert verify_password("migrate123", new_hash) is True
