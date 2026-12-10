"""Integration tests for marketplace plugin catalog and install toggles."""


def test_marketplace_catalog_install_toggle_and_uninstall(client):
    cat = client.get("/api/marketplace?category=Security")
    assert cat.status_code == 200
    assert cat.get_json()["plugins"][0]["id"] == "soc2-compliance-pack"
    assert cat.get_json()["plugins"][0]["installed"] is False

    inst = client.post("/api/marketplace/soc2-compliance-pack/install", json={"config": {"strict": True}})
    assert inst.status_code == 201
    assert inst.get_json()["plugin"]["installed"] is True

    tog = client.post("/api/marketplace/soc2-compliance-pack/toggle")
    assert tog.status_code == 200
    assert tog.get_json()["enabled"] is False

    uninst = client.delete("/api/marketplace/soc2-compliance-pack")
    assert uninst.status_code == 200

    assert client.post("/api/marketplace/nonexistent/install").status_code == 404
