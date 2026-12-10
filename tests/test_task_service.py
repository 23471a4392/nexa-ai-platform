"""Integration tests for task filtering, field updates, and collaboration comments."""


def test_task_filtering_patching_and_comments(client):
    high_tasks = client.get("/api/tasks?priority=High").get_json()
    assert all(t["priority"] == "High" for t in high_tasks)

    created = client.post(
        "/api/tasks",
        json={"title": "Verify Rate Limiter Metrics", "priority": "Medium", "target_role": "engineer"},
    )
    assert created.status_code == 201
    tid = created.get_json()["id"]

    patched = client.patch(f"/api/tasks/{tid}", json={"priority": "Critical", "status": "In Progress"})
    assert patched.status_code == 200
    assert patched.get_json()["task"]["priority"] == "Critical"

    cmt = client.post(f"/api/tasks/{tid}/comments", json={"body": "P95 latency looks healthy under load."})
    assert cmt.status_code == 201

    detail = client.get(f"/api/tasks/{tid}").get_json()
    assert len(detail["comments"]) == 1
    assert "P95 latency" in detail["comments"][0]["body"]

    assert client.post(f"/api/tasks/{tid}/comments", json={"body": "  "}).status_code == 422
    assert client.get("/api/tasks/task_missing").status_code == 404
