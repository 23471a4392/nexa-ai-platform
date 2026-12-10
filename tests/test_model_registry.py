"""Unit and integration tests for AI model registry and token cost estimation."""
from services.model_registry import estimate_inference_cost, get_model, list_models


def test_model_registry_lookup_and_cost_calculation():
    assert len(list_models()) >= 5
    coding_models = list_models(capability="coding")
    assert any(m["id"] == "nexa-code-specialist" for m in coding_models)
    assert get_model("Nexa Flash 2.0")["id"] == "nexa-flash-2"

    cost = estimate_inference_cost("nexa-reasoner-pro", input_tokens=1000, output_tokens=2000)
    assert cost["total_cost_usd"] == round(0.003 + 2 * 0.009, 6)


def test_models_endpoints(client):
    res = client.get("/api/models?capability=rag")
    assert res.status_code == 200
    assert res.get_json()["count"] >= 3

    detail = client.get("/api/models/nexa-code-specialist")
    assert detail.status_code == 200
    assert detail.get_json()["family"] == "coding"

    assert client.get("/api/models/unknown-model").status_code == 404

    est = client.post("/api/models/estimate-cost", json={"model": "nexa-flash-2", "input_tokens": 5000, "output_tokens": 1000})
    assert est.status_code == 200
    assert est.get_json()["total_cost_usd"] > 0
