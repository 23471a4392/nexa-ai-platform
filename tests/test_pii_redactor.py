"""Unit and integration tests for PII detection and redaction filter."""
from services.pii_redactor import detect_and_redact_pii


def test_pii_redactor_masks_sensitive_entities():
    sample = (
        "Contact jane.doe@example.com or call 415-555-0199. "
        "SSN: 123-45-6789, Card: 4111-2222-3333-4444, Token: nx_live_abcdef1234567890."
    )
    res = detect_and_redact_pii(sample)
    assert res["contains_pii"] is True
    assert res["redaction_count"] == 5
    text = res["redacted_text"]
    assert "jane.doe@example.com" not in text
    assert "123-45-6789" not in text
    assert "4111-2222-3333-4444" not in text
    assert "nx_live_abcdef1234567890" not in text
    assert "[REDACTED_EMAIL]" in text
    assert "[REDACTED_SSN]" in text
    assert "[REDACTED_SECRET]" in text


def test_pii_redact_endpoint_and_document_ingestion_flag(client):
    preview = client.post("/api/documents/redact", json={"text": "Email alice@corp.io for access."})
    assert preview.status_code == 200
    assert preview.get_json()["redaction_count"] == 1
    assert "[REDACTED_EMAIL]" in preview.get_json()["redacted_text"]

    doc_res = client.post(
        "/api/documents",
        json={
            "name": "Customer_Notes.txt",
            "type": "TXT",
            "content": "Customer email bob@company.com and phone 212-555-8899.",
            "redact_pii": True,
        },
    )
    assert doc_res.status_code == 201
    doc_data = doc_res.get_json()
    assert doc_data["pii_redactions"] == 2

    fetched = client.get(f"/api/documents/{doc_data['id']}").get_json()
    assert "bob@company.com" not in fetched["content"]
    assert "[REDACTED_EMAIL]" in fetched["content"]
