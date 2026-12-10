"""End-to-end integration tests across Agents, Workflows, Prompts, Models, Scheduler, and Webhooks."""
from services.webhook_service import verify_webhook_signature


def test_end_to_end_agent_workflow_prompt_scheduler_orchestration(client):
    eng_login = client.post("/api/auth/login", json={"email": "engineer@nexa.ai", "password": "engineer123"})
    assert eng_login.status_code == 200
    headers = {"Authorization": f"Bearer {eng_login.get_json()['token']}"}

    # 1. Create & clone an agent with calculator + doc retrieval tools
    ag = client.post(
        "/api/agents",
        json={
            "name": "Compliance Quant Agent",
            "role": "Engineering",
            "model": "Nexa Code Specialist",
            "tools": ["Document Retrieval", "Safe Calculator"],
        },
        headers=headers,
    )
    assert ag.status_code == 201
    agent_id = ag.get_json()["id"]

    # 2. Prompt creation, revision, diff, and evaluation
    p = client.post(
        "/api/prompts",
        json={"title": "E2E Audit Prompt", "category": "Audit", "template": "Audit {{system}} controls."},
        headers=headers,
    )
    pid = p.get_json()["id"]
    client.put(f"/api/prompts/{pid}", json={"template": "Audit {{system}} SOC2 controls."}, headers=headers)
    assert client.get(f"/api/prompts/{pid}/diff?v1=1&v2=2", headers=headers).get_json()["changed"] is True

    eval_res = client.post(
        "/api/evaluations",
        json={
            "prompt_id": pid,
            "model": "Nexa Reasoner Pro",
            "cases": [{"variables": {"system": "SOC2"}, "expected_keywords": ["soc2", "audit"]}],
        },
        headers=headers,
    )
    assert eval_res.status_code == 201
    assert eval_res.get_json()["evaluation"]["passed_count"] == 1

    # 3. Build DAG workflow invoking the new agent and schedule it via cron
    wf = client.post(
        "/api/workflows",
        json={
            "name": "E2E Governance DAG",
            "nodes": [
                {"id": "guard", "type": "guardrail", "depends_on": []},
                {"id": "agent_step", "type": "agent", "agent_id": agent_id, "depends_on": ["guard"]},
            ],
        },
        headers=headers,
    )
    wf_id = wf.get_json()["workflow"]["id"]

    job = client.post(
        "/api/jobs",
        json={"name": "Hourly E2E Workflow", "cron_expr": "0 * * * *", "target_type": "workflow", "target_id": wf_id},
        headers=headers,
    )
    job_id = job.get_json()["job"]["id"]
    trig = client.post(f"/api/jobs/{job_id}/trigger", headers=headers)
    assert trig.status_code == 200
    assert trig.get_json()["outcome"]["status"] == "completed"

    # 4. Register webhook and dispatch completion receipt
    wh = client.post(
        "/api/webhooks",
        json={"name": "Workflow Hook", "target_url": "https://hooks.nexa.ai/wf", "events": ["workflow.completed"]},
        headers=headers,
    ).get_json()["webhook"]
    client.post("/api/webhooks/dispatch", json={"event_type": "workflow.completed", "payload": {"wf_id": wf_id}}, headers=headers)
    deliv = client.get(f"/api/webhooks/{wh['id']}/deliveries", headers=headers).get_json()["deliveries"][0]
    assert verify_webhook_signature(wh["secret"], deliv["payload_json"], deliv["signature"]) is True
