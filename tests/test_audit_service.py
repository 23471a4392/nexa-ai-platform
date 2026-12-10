"""Integration tests for audit log filtering, pagination, and compliance export."""
import json


def test_audit_log_filtering_pagination_and_export(client):
    all_logs = client.get("/api/audit-logs").get_json()
    assert isinstance(all_logs, list)
    assert len(all_logs) >= 3

    filtered = client.get("/api/audit-logs/query?action=DOCUMENT_INDEX&limit=10&offset=0")
    assert filtered.status_code == 200
    fdata = filtered.get_json()
    assert fdata["total"] >= 1
    assert all(row["action"] == "DOCUMENT_INDEX" for row in fdata["logs"])

    csv_res = client.get("/api/audit-logs/export?format=csv")
    assert csv_res.status_code == 200
    assert "user_name,action,details" in csv_res.data.decode("utf-8")

    json_res = client.get("/api/audit-logs/export?format=json")
    assert json_res.status_code == 200
    assert "logs" in json.loads(json_res.data.decode("utf-8"))
