"""Integration tests for AI response feedback collection and summary analytics."""


def test_message_feedback_upsert_validation_and_summary(client):
    # Seeded message m3 belongs to chat_1
    bad = client.post("/api/messages/m3/feedback", json={"rating": "meh"})
    assert bad.status_code == 422

    missing = client.post("/api/messages/m_missing/feedback", json={"rating": "up"})
    assert missing.status_code == 404

    fb1 = client.post("/api/messages/m3/feedback", json={"rating": "up", "comment": "Accurate RAG steps"})
    assert fb1.status_code == 201
    assert fb1.get_json()["feedback"]["rating"] == "up"

    # Update rating for same user + message
    fb2 = client.post("/api/messages/m3/feedback", json={"rating": "down", "comment": "Need code example"})
    assert fb2.status_code == 201

    summary = client.get("/api/feedback/summary").get_json()
    assert summary["total"] == 1
    assert summary["negative"] == 1
    assert summary["satisfaction_rate"] == 0.0
