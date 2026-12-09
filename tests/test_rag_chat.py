"""Integration tests for RAG-grounded chat responses and inline citations."""


def test_chat_message_retrieves_grounded_document_citations(client):
    client.post(
        "/api/documents",
        json={
            "name": "Quantum_Key_Protocol.md",
            "type": "Markdown",
            "content": "Quantum Key Protocol rotates lattice cryptographic keys every 15 minutes across edge nodes.",
        },
    )
    chat_res = client.post("/api/chats", json={"title": "Security Protocol Q&A"})
    assert chat_res.status_code == 201
    chat_id = chat_res.get_json()["id"]

    msg_res = client.post(
        f"/api/chats/{chat_id}/messages",
        json={"text": "How often does Quantum Key Protocol rotate lattice cryptographic keys?"},
    )
    assert msg_res.status_code == 200
    data = msg_res.get_json()
    assert data["grounded"] is True
    assert len(data["citations"]) >= 1
    assert any(c["document_name"] == "Quantum_Key_Protocol.md" for c in data["citations"])
    assert "[Quantum_Key_Protocol.md#chunk-" in data["ai_message"]["text"]
