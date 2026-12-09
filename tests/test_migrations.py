"""Unit and integration tests for SQLite schema migration runner."""
from migrations import get_migration_status, run_migrations


def test_migrations_apply_idempotently(client):
    first = run_migrations()
    second = run_migrations()
    assert isinstance(first, list)
    assert second == []

    status = get_migration_status()
    assert status["pending_count"] == 0
    assert status["applied_count"] >= 4

    res = client.get("/api/system/migrations")
    assert res.status_code == 200
    data = res.get_json()
    assert data["pending_count"] == 0
    versions = [m["version"] for m in data["applied"]]
    assert "0001_core_indexes" in versions
    assert "0004_agent_runs_table" in versions
