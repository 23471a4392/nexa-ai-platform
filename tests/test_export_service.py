"""Unit and integration tests for knowledge base CSV and JSON export."""
import json
from services.export_service import _safe_csv_cell


def test_csv_formula_injection_neutralization():
    assert _safe_csv_cell("=CMD|'/C calc'!A0").startswith("'=")
    assert _safe_csv_cell("+SUM(1,2)").startswith("'+")
    assert _safe_csv_cell("Normal_Report.pdf") == "Normal_Report.pdf"


def test_export_documents_json_and_csv_endpoints(client):
    json_res = client.get("/api/documents/export?format=json")
    assert json_res.status_code == 200
    assert "attachment;" in json_res.headers.get("Content-Disposition", "")
    parsed = json.loads(json_res.data.decode("utf-8"))
    assert parsed["count"] >= 4
    assert len(parsed["documents"]) == parsed["count"]

    csv_res = client.get("/api/documents/export?format=csv&type=PDF")
    assert csv_res.status_code == 200
    csv_text = csv_res.data.decode("utf-8")
    assert "id,name,doc_type" in csv_text
    assert "Q3_Financial_Analysis.pdf" in csv_text

    bad = client.get("/api/documents/export?format=xml")
    assert bad.status_code == 422
