"""Integration tests for A/B model and prompt experiment tracking."""


def test_ab_experiment_assignment_and_conversion_tracking(client):
    created = client.post(
        "/api/experiments",
        json={"name": "RAG Prompt v1 vs v2", "variant_a": "Concise", "variant_b": "Detailed", "split_pct": 50},
    )
    assert created.status_code == 201
    exp_id = created.get_json()["experiment"]["id"]

    # Deterministic assignment for same subject
    a1 = client.post(f"/api/experiments/{exp_id}/assign", json={"subject_id": "user_42"}).get_json()
    a2 = client.post(f"/api/experiments/{exp_id}/assign", json={"subject_id": "user_42"}).get_json()
    assert a1["assigned_variant"] == a2["assigned_variant"]

    # Record conversion on assigned variant
    conv = client.post(f"/api/experiments/{exp_id}/convert", json={"variant": a1["assigned_variant"]})
    assert conv.status_code == 200
    assert conv.get_json()["experiment"]["leader"] == a1["assigned_variant"]

    assert client.post(f"/api/experiments/{exp_id}/convert", json={"variant": "C"}).status_code == 422
    assert len(client.get("/api/experiments").get_json()["experiments"]) >= 1
