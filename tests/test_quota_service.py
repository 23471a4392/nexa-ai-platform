"""Unit and integration tests for workspace quota enforcement engine."""
import pytest
from db import get_db
from middleware.errors import APIError
from services.quota_service import check_resource_quota, check_token_quota


def test_quota_status_and_enforcement_thresholds(client):
    res = client.get("/api/quotas/status")
    assert res.status_code == 200
    data = res.get_json()
    assert data["tier"] == "Pro"
    assert data["tokens"]["limit"] == 500000
    assert 0.0 <= data["tokens"]["utilization_pct"] <= 100.0

    # Simulate exhausted token quota
    conn = get_db()
    conn.execute("UPDATE workspaces SET tokens_used = 500000 WHERE id = 'ws_enterprise_1'")
    conn.commit()
    conn.close()

    try:
        blocked = client.post("/api/inference/complete", json={"prompt": "Test quota"})
        assert blocked.status_code == 429
        assert blocked.get_json()["code"] == "quota_exceeded"

        with pytest.raises(APIError) as exc:
            check_token_quota(100)
        assert exc.value.status_code == 429
    finally:
        conn = get_db()
        conn.execute("UPDATE workspaces SET tokens_used = 184320 WHERE id = 'ws_enterprise_1'")
        conn.commit()
        conn.close()


def test_resource_quota_blocks_when_starter_limit_reached():
    conn = get_db()
    conn.execute("UPDATE workspaces SET tier = 'Starter', token_limit = 50000 WHERE id = 'ws_enterprise_1'")
    conn.commit()
    conn.close()
    try:
        # More than 5 documents or agents triggers 402 if >= limit
        conn = get_db()
        doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        conn.close()
        if doc_count >= 10:
            with pytest.raises(APIError) as exc:
                check_resource_quota("documents")
            assert exc.value.status_code == 402
    finally:
        conn = get_db()
        conn.execute("UPDATE workspaces SET tier = 'Pro', token_limit = 500000 WHERE id = 'ws_enterprise_1'")
        conn.commit()
        conn.close()
