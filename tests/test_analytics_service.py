"""Unit and integration tests for analytics time-series, model breakdown, and latency percentiles."""
from services.analytics_service import compute_percentile


def test_percentile_interpolation():
    assert compute_percentile([], 95) == 0.0
    assert compute_percentile([42.0], 99) == 42.0
    vals = [10, 20, 30, 40, 50]
    assert compute_percentile(vals, 50) == 30.0
    assert compute_percentile(vals, 95) >= 48.0


def test_analytics_timeseries_and_models_endpoints(client):
    ts = client.get("/api/analytics/timeseries?timeframe=7d")
    assert ts.status_code == 200
    data = ts.get_json()
    assert data["timeframe"] == "7d"
    assert len(data["series"]) == 7
    assert "p95" in data["latency_ms"]

    models = client.get("/api/analytics/models")
    assert models.status_code == 200
    assert models.get_json()["total_models_active"] >= 2
