"""Unit and integration tests for outbound webhook registry and HMAC signing."""
from services.webhook_service import sign_webhook_payload, verify_webhook_signature


def test_webhook_hmac_signing_and_verification():
    secret = "whsec_test_secret_123"
    body = '{"event":"document.indexed"}'
    sig = sign_webhook_payload(secret, body)
    assert sig.startswith("sha256=")
    assert verify_webhook_signature(secret, body, sig) is True
    assert verify_webhook_signature(secret, body + "x", sig) is False


def test_webhooks_crud_and_dispatch_endpoints(client):
    bad = client.post("/api/webhooks", json={"name": "Bad", "target_url": "ftp://invalid"})
    assert bad.status_code == 422

    reg = client.post(
        "/api/webhooks",
        json={"name": "Audit Stream", "target_url": "https://hooks.example.com/nexa", "events": ["agent.completed"]},
    )
    assert reg.status_code == 201
    wh = reg.get_json()["webhook"]
    wh_id = wh["id"]
    secret = wh["secret"]

    disp = client.post("/api/webhooks/dispatch", json={"event_type": "agent.completed", "payload": {"agent": "agent_1"}})
    assert disp.status_code == 200
    assert disp.get_json()["dispatched"] == 1

    delivs = client.get(f"/api/webhooks/{wh_id}/deliveries").get_json()
    assert delivs["count"] == 1
    d0 = delivs["deliveries"][0]
    assert verify_webhook_signature(secret, d0["payload_json"], d0["signature"]) is True

    assert client.delete(f"/api/webhooks/{wh_id}").status_code == 200
