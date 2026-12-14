"""End-to-end integration tests across Phase 4 enterprise endpoints."""


def test_phase4_billing_quotas_analytics_and_audit_flow(client):
    quota_res = client.get("/api/quotas/status")
    assert quota_res.status_code == 200
    assert "tokens" in quota_res.get_json()

    bill_res = client.get("/api/billing/estimate")
    assert bill_res.status_code == 200

    inv_res = client.post("/api/billing/invoices/generate", json={"period": "2026-12"})
    assert inv_res.status_code in (200, 201)

    bill_csv = client.get("/api/billing/export")
    assert bill_csv.status_code == 200
    assert "text/csv" in bill_csv.content_type

    ts_res = client.get("/api/analytics/timeseries?days=7")
    assert ts_res.status_code == 200

    models_res = client.get("/api/analytics/models")
    assert models_res.status_code == 200

    audit_q = client.get("/api/audit-logs/query?limit=10")
    assert audit_q.status_code == 200

    audit_csv = client.get("/api/audit-logs/export")
    assert audit_csv.status_code == 200
    assert "text/csv" in audit_csv.content_type


def test_phase4_settings_flags_experiments_backup_and_metrics(client):
    put_res = client.put("/api/settings", json={"retention_days": 90, "strict_rag_mode": True})
    assert put_res.status_code == 200
    assert client.get("/api/settings").get_json()["settings"]["retention_days"] == 90

    flag_res = client.post(
        "/api/feature-flags",
        json={"flag_key": "beta_eval_matrix", "enabled": True, "rollout_pct": 100},
    )
    assert flag_res.status_code in (200, 201)
    eval_res = client.get("/api/feature-flags/evaluate/beta_eval_matrix")
    assert eval_res.status_code == 200
    assert eval_res.get_json()["active"] is True

    exp_res = client.post(
        "/api/experiments",
        json={"name": "Retriever Alpha", "variant_a": "bm25", "variant_b": "hybrid", "split_pct": 50},
    )
    assert exp_res.status_code in (200, 201)

    snap_res = client.get("/api/admin/backup")
    assert snap_res.status_code == 200
    snap = snap_res.get_json()
    assert client.post("/api/admin/backup/verify", json=snap).get_json()["valid"] is True

    metrics_res = client.get("/metrics")
    assert metrics_res.status_code == 200
    assert "nexa_http_requests_total" in metrics_res.get_data(as_text=True)
