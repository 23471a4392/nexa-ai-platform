"""Unit and integration tests for multi-format document parser and upload endpoint."""
import io
from services.doc_parser import detect_doc_type, format_size_bytes, parse_document_bytes


def test_parse_json_csv_html_and_markdown():
    json_text, jt = parse_document_bytes(b'{"service": "NexaAI", "metrics": {"uptime": 99.9}}', "config.json")
    assert jt == "JSON"
    assert "service: NexaAI" in json_text
    assert "metrics.uptime: 99.9" in json_text

    csv_text, ct = parse_document_bytes(b"name,role\nSarah,Engineer\nMarcus,Operator", "team.csv")
    assert ct == "CSV"
    assert "name: Sarah | role: Engineer" in csv_text

    html_text, ht = parse_document_bytes(b"<html><script>bad()</script><body><h1>Policy</h1><p>SOC2 Guide</p></body></html>", "policy.html")
    assert ht == "HTML"
    assert "Policy" in html_text and "bad()" not in html_text

    md_text, mt = parse_document_bytes(b"See [Architecture Spec](https://example.com) for details.", "notes.md")
    assert mt == "Markdown"
    assert "See Architecture Spec for details." == md_text
    assert detect_doc_type("unknown.xyz") == "TXT"
    assert format_size_bytes(2048) == "2.0 KB"


def test_multipart_document_upload_endpoint(client):
    payload = io.BytesIO(b"model,latency_ms\nNexa Reasoner Pro,42\nNexa Flash 2.0,18")
    res = client.post(
        "/api/documents/upload",
        data={"file": (payload, "benchmarks.csv")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 201
    data = res.get_json()
    assert data["doc_type"] == "CSV"
    assert data["chunks_count"] >= 1
    assert data["name"] == "benchmarks.csv"
