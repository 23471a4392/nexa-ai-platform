"""Integration tests for Prometheus /metrics exposition and latency histogram collector."""


def test_prometheus_metrics_and_json_summary_endpoints(client):
    client.get("/api/health")
    client.get("/api/dashboard")

    prom = client.get("/metrics")
    assert prom.status_code == 200
    body = prom.data.decode("utf-8")
    assert "nexa_http_requests_total" in body
    assert "nexa_http_request_duration_seconds_bucket" in body
    assert "nexa_documents_total" in body
    assert "nexa_tokens_used_total" in body

    summary = client.get("/api/metrics/summary")
    assert summary.status_code == 200
    data = summary.get_json()
    assert data["total_requests"] >= 2
    assert data["avg_latency_ms"] >= 0.0
