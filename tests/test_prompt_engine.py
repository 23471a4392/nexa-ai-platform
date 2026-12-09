"""Unit and integration tests for prompt template variable extraction and rendering."""
import pytest
from middleware.errors import APIError
from services.prompt_engine import extract_template_variables, render_prompt_template


def test_extract_and_render_with_defaults_and_strict_checks():
    tpl = "Summarize {{topic}} in a {{tone|concise}} style for {{audience}}."
    specs = extract_template_variables(tpl)
    assert [s["name"] for s in specs] == ["topic", "tone", "audience"]
    assert specs[1]["default"] == "concise"

    ok = render_prompt_template(tpl, {"topic": "RAG latency", "audience": "engineers"})
    assert ok["rendered"] == "Summarize RAG latency in a concise style for engineers."
    assert ok["token_estimate"] >= 6

    with pytest.raises(APIError) as exc:
        render_prompt_template(tpl, {"topic": "RAG"})
    assert exc.value.status_code == 422
    assert "audience" in exc.value.details["missing"]


def test_prompt_render_and_preview_endpoints(client):
    prev = client.post(
        "/api/prompts/preview",
        json={"template": "Hello {{user|Guest}}!", "variables": {}},
    )
    assert prev.status_code == 200
    assert prev.get_json()["rendered"] == "Hello Guest!"

    # prompt_1 is seeded with variables document_content, focus_area
    missing = client.post("/api/prompts/prompt_1/render", json={"variables": {"document_content": "Q3 growth"}})
    assert missing.status_code == 422
    assert missing.get_json()["code"] == "missing_template_variables"

    ok = client.post(
        "/api/prompts/prompt_1/render",
        json={"variables": {"document_content": "Q3 growth 18%", "focus_area": "Revenue"}},
    )
    assert ok.status_code == 200
    assert "Q3 growth 18%" in ok.get_json()["rendered"]
