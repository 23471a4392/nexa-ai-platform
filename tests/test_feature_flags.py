"""Unit and integration tests for feature flags and deterministic rollouts."""
from services.feature_flags_service import evaluate_flag


def test_feature_flags_role_and_percentage_rollout(client):
    res = client.get("/api/feature-flags")
    assert res.status_code == 200
    assert len(res.get_json()["flags"]) >= 4

    # Deterministic bucketing returns identical results across repeated calls
    r1 = evaluate_flag("experimental_eval_matrix", user_id="u_test_1", user_role="engineer")
    r2 = evaluate_flag("experimental_eval_matrix", user_id="u_test_1", user_role="engineer")
    assert r1 == r2

    # Role restriction check: member cannot access agent_dag_workflows
    mem_eval = evaluate_flag("agent_dag_workflows", user_id="u_member", user_role="member")
    assert mem_eval["active"] is False
    assert mem_eval["reason"] == "role_restricted"

    # Admin creates/updates a custom flag
    adm = client.post("/api/auth/login", json={"email": "admin@nexa.ai", "password": "admin123"})
    headers = {"Authorization": f"Bearer {adm.get_json()['token']}"}
    up = client.post(
        "/api/feature-flags",
        json={"flag_key": "beta_streaming", "enabled": True, "rollout_pct": 100, "description": "Beta SSE"},
        headers=headers,
    )
    assert up.status_code == 201
    ev = client.get("/api/feature-flags/evaluate/beta_streaming", headers=headers)
    assert ev.status_code == 200
    assert ev.get_json()["active"] is True
