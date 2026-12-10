"""Integration tests for notification unread counts, deletion, and clearing."""


def test_notifications_unread_count_delete_and_clear(client):
    reg = client.post(
        "/api/auth/register",
        json={"name": "Notif Tester", "email": "notif.tester@nexa.ai", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {reg.get_json()['token']}"}

    # Create a task assigned to this user to generate a notification
    uid = reg.get_json()["user"]["id"]
    client.post("/api/tasks", json={"title": "Check Alerts", "assigned_to_user_id": uid}, headers=headers)

    cnt = client.get("/api/notifications/unread-count", headers=headers)
    assert cnt.status_code == 200
    assert cnt.get_json()["unread_count"] >= 1

    notifs = client.get("/api/notifications", headers=headers).get_json()
    personal = [n for n in notifs if n["recipient_id"] == uid]
    assert len(personal) >= 1

    del_res = client.delete(f"/api/notifications/{personal[0]['id']}", headers=headers)
    assert del_res.status_code == 200
    assert client.delete("/api/notifications/notif_missing", headers=headers).status_code == 404

    clr = client.post("/api/notifications/clear", headers=headers)
    assert clr.status_code == 200
    assert client.get("/api/notifications/unread-count", headers=headers).get_json()["unread_count"] == 0
