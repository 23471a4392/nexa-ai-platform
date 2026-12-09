"""Unit and integration tests for multi-step DAG workflow engine."""
import pytest
from services.workflow_engine import validate_dag


def test_validate_dag_orders_dependencies_and_rejects_cycles():
    ordered = validate_dag([
        {"id": "summarize", "type": "tool", "depends_on": ["retrieve"]},
        {"id": "guard", "type": "guardrail", "depends_on": []},
        {"id": "retrieve", "type": "tool", "depends_on": ["guard"]},
    ])
    assert [n["id"] for n in ordered] == ["guard", "retrieve", "summarize"]

    with pytest.raises(ValueError, match="Cycle"):
        validate_dag([
            {"id": "a", "depends_on": ["b"]},
            {"id": "b", "depends_on": ["a"]},
        ])


def test_workflow_create_run_and_history_endpoints(client):
    bad = client.post("/api/workflows", json={"name": "Bad Cycle", "nodes": [{"id": "x", "depends_on": ["x"]}]})
    assert bad.status_code == 422

    wf_res = client.post(
        "/api/workflows",
        json={
            "name": "Compliance Audit Pipeline",
            "description": "Guardrail -> Doc Search -> Stats",
            "nodes": [
                {"id": "step_guard", "type": "guardrail", "depends_on": []},
                {"id": "step_search", "type": "tool", "tool": "doc_search", "depends_on": ["step_guard"]},
                {"id": "step_stats", "type": "tool", "tool": "text_stats", "depends_on": ["step_search"]},
            ],
        },
    )
    assert wf_res.status_code == 201
    wf_id = wf_res.get_json()["workflow"]["id"]

    run_res = client.post(f"/api/workflows/{wf_id}/run", json={"input": "SOC2 audit compliance"})
    assert run_res.status_code == 200
    run_data = run_res.get_json()
    assert run_data["status"] == "completed"
    assert [s["node_id"] for s in run_data["steps"]] == ["step_guard", "step_search", "step_stats"]

    runs_res = client.get(f"/api/workflows/{wf_id}/runs")
    assert runs_res.status_code == 200
    assert runs_res.get_json()["count"] == 1
