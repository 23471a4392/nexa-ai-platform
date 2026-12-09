"""Unit and integration tests for sandboxed agent tool registry and runtime."""
import pytest
from services.tool_runtime import execute_tool


def test_calculator_safety_and_text_stats():
    calc = execute_tool("calculator", {"expression": "(12 + 8) * 3 / 2"})
    assert calc["output"]["result"] == 30.0

    with pytest.raises(ValueError):
        execute_tool("calculator", {"expression": "__import__('os').system('echo hi')"})

    stats = execute_tool("text_stats", {"text": "NexaAI tool runtime test"})
    assert stats["output"]["words"] == 4


def test_tools_endpoints(client):
    list_res = client.get("/api/tools")
    assert list_res.status_code == 200
    names = [t["id"] for t in list_res.get_json()["tools"]]
    assert "doc_search" in names
    assert "calculator" in names

    exec_res = client.post("/api/tools/execute", json={"tool": "Document Retrieval", "args": {"query": "SOC2", "top_k": 2}})
    assert exec_res.status_code == 200
    assert exec_res.get_json()["output"]["count"] >= 1

    bad = client.post("/api/tools/execute", json={"tool": "nonexistent_tool"})
    assert bad.status_code == 404
