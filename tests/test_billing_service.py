"""Unit and integration tests for metered billing, invoice generation, and CSV export."""
from services.billing_service import calculate_metered_bill


def test_metered_bill_and_invoice_endpoints(client):
    bill = calculate_metered_bill()
    assert bill["base_subscription_usd"] >= 0
    assert bill["total_due_usd"] >= bill["base_subscription_usd"]

    est = client.get("/api/billing/estimate")
    assert est.status_code == 200
    assert "total_due_usd" in est.get_json()

    # Non-admin member cannot generate invoices
    mem = client.post("/api/auth/login", json={"email": "member@nexa.ai", "password": "member123"})
    mem_headers = {"Authorization": f"Bearer {mem.get_json()['token']}"}
    assert client.post("/api/billing/invoices/generate", json={}, headers=mem_headers).status_code == 403

    # Admin generates invoice and exports CSV
    adm = client.post("/api/auth/login", json={"email": "admin@nexa.ai", "password": "admin123"})
    adm_headers = {"Authorization": f"Bearer {adm.get_json()['token']}"}
    inv = client.post("/api/billing/invoices/generate", json={"status": "Pending"}, headers=adm_headers)
    assert inv.status_code == 201
    inv_id = inv.get_json()["invoice"]["id"]

    csv_res = client.get("/api/billing/export", headers=adm_headers)
    assert csv_res.status_code == 200
    assert inv_id in csv_res.data.decode("utf-8")
