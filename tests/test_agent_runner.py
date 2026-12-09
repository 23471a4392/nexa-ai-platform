"""Integration tests for persistent agent execution runtime and run logs."""


def test_agent_execution_persists_steps_and_blocks_paused_agent(client):
    run_res = client.post("/api/agents/agent_1/run", json={"task": "Summarize SOC2 compliance status"})
    assert run_res.status_code == 200
    data = run_res.get_json()
    assert data["status"] == "completed"
    assert data["run_id"].startswith("run_")
    assert len(data["steps"]) >= 2

    hist = client.get("/api/agents/agent_1/runs")
    assert hist.status_code == 200
    assert hist.get_json()["count"] >= 1
    assert hist.get_json()["runs"][0]["id"] == data["run_id"]

    # agent_3 is seeded as Paused
    paused = client.post("/api/agents/agent_3/run", json={"task": "Test paused"})
    assert paused.status_code == 409
