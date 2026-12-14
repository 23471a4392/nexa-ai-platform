"""Tests for SQLite WAL journal configuration and transactional db_session helper."""
import pytest


def test_sqlite_wal_mode_enabled():
    from db import get_db

    conn = get_db()
    mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
    fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    conn.close()
    assert str(mode).lower() == "wal"
    assert int(fk) == 1


def test_db_session_commits_and_rolls_back():
    from db import db_session, get_db

    with db_session() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO workspace_settings (workspace_id, settings_json, updated_by, updated_at) VALUES (?, ?, ?, ?)",
            ("ws_test_wal", '{"wal": true}', "test", "2026-12-14T00:00:00Z"),
        )

    conn = get_db()
    row = conn.execute("SELECT settings_json FROM workspace_settings WHERE workspace_id = 'ws_test_wal'").fetchone()
    conn.close()
    assert row is not None

    with pytest.raises(RuntimeError):
        with db_session() as conn:
            conn.execute("DELETE FROM workspace_settings WHERE workspace_id = 'ws_test_wal'")
            raise RuntimeError("trigger rollback")

    conn2 = get_db()
    still_exists = conn2.execute("SELECT settings_json FROM workspace_settings WHERE workspace_id = 'ws_test_wal'").fetchone()
    conn2.close()
    assert still_exists is not None
