"""Integration tests for prompt version history and unified diff comparison."""


def test_prompt_version_history_and_diff_endpoints(client):
    created = client.post(
        "/api/prompts",
        json={"title": "Release Notes Helper", "category": "Docs", "template": "Summarize {{changes}} briefly."},
    )
    assert created.status_code == 201
    pid = created.get_json()["id"]

    upd = client.put(
        f"/api/prompts/{pid}",
        json={"template": "Summarize {{changes}} in bullet points for {{audience}}.", "commit_note": "Add audience"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["version"]["version_num"] == 2

    vers = client.get(f"/api/prompts/{pid}/versions")
    assert vers.status_code == 200
    assert vers.get_json()["count"] == 2

    diff_res = client.get(f"/api/prompts/{pid}/diff?v1=1&v2=2")
    assert diff_res.status_code == 200
    diff_data = diff_res.get_json()
    assert diff_data["changed"] is True
    assert "+Summarize {{changes}} in bullet points" in diff_data["diff"]
