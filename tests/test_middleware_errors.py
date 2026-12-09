"""Unit and integration tests for request ID middleware, timing headers, and JSON error handling."""
from middleware.errors import APIError
from utils.responses import ok, created, error_response


def test_request_id_generated_and_timing_attached(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert "X-Request-ID" in res.headers
    assert res.headers["X-Request-ID"].startswith("req_")
    assert "X-Response-Time-Ms" in res.headers
    assert float(res.headers["X-Response-Time-Ms"]) >= 0.0


def test_request_id_propagated_from_client(client):
    res = client.get("/api/health", headers={"X-Request-ID": "custom-trace-987"})
    assert res.status_code == 200
    assert res.headers.get("X-Request-ID") == "custom-trace-987"


def test_unknown_api_route_returns_json_404(client):
    res = client.get("/api/nonexistent/resource")
    assert res.status_code == 404
    data = res.get_json()
    assert data["code"] == "not_found"
    assert data["status"] == 404
    assert data["path"] == "/api/nonexistent/resource"
    assert data["request_id"].startswith("req_")


def test_method_not_allowed_returns_json_405(client):
    res = client.delete("/api/health")
    assert res.status_code == 405
    data = res.get_json()
    assert data["code"] == "method_not_allowed"
    assert data["status"] == 405


def test_api_error_serialization_and_response_helpers():
    from app import app
    with app.test_request_context("/api/test"):
        err = APIError("Invalid parameter", status_code=422, code="validation_error", details={"field": "name"})
        payload = err.to_dict()
        assert payload["error"] == "Invalid parameter"
        assert payload["status"] == 422
        assert payload["code"] == "validation_error"
        assert payload["details"]["field"] == "name"

        resp_ok, code_ok = ok({"hello": "world"}, meta={"v": 1})
        assert code_ok == 200
        assert resp_ok.get_json()["meta"]["v"] == 1

        resp_created, code_created = created({"id": "123"})
        assert code_created == 201

        resp_err, code_err = error_response("Bad input", 400, "bad_input")
        assert code_err == 400
        assert resp_err.get_json()["code"] == "bad_input"
