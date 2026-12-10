"""Unit and integration tests for cron-expression validator and job scheduler."""
import pytest
from services.job_scheduler import compute_next_run, validate_cron_expression


def test_cron_validation_and_next_run():
    assert validate_cron_expression("*/15 * * * *") == "*/15 * * * *"
    assert "T" in compute_next_run("0 2 * * *")

    with pytest.raises(ValueError):
        validate_cron_expression("invalid cron")


def test_scheduled_jobs_crud_and_trigger_endpoints(client):
    bad = client.post("/api/jobs", json={"name": "Bad", "cron_expr": "99 99 99", "target_type": "reindex", "target_id": "all"})
    assert bad.status_code == 422

    created = client.post(
        "/api/jobs",
        json={
            "name": "Nightly Agent Audit",
            "cron_expr": "0 2 * * *",
            "target_type": "agent",
            "target_id": "agent_1",
            "payload": {"task": "Run nightly compliance verification"},
        },
    )
    assert created.status_code == 201
    job_id = created.get_json()["job"]["id"]

    trig = client.post(f"/api/jobs/{job_id}/trigger")
    assert trig.status_code == 200
    assert trig.get_json()["outcome"]["status"] == "completed"

    tog = client.post(f"/api/jobs/{job_id}/toggle")
    assert tog.status_code == 200
    assert tog.get_json()["enabled"] is False

    assert client.delete(f"/api/jobs/{job_id}").status_code == 200
