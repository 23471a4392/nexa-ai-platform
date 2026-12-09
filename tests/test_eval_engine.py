"""Unit and integration tests for automated prompt benchmark and evaluation scoring."""
from services.eval_engine import score_candidate_output


def test_score_candidate_output_combines_keywords_and_semantics():
    high = score_candidate_output(
        "SOC2 compliance audit verified continuous monitoring and RBAC.",
        expected_keywords=["soc2", "compliance", "rbac"],
        expected_text="SOC2 compliance audit with RBAC monitoring",
    )
    low = score_candidate_output(
        "Unrelated weather report for tomorrow.",
        expected_keywords=["soc2", "compliance", "rbac"],
        expected_text="SOC2 compliance audit with RBAC monitoring",
    )
    assert high > 0.7
    assert low < 0.3


def test_evaluations_endpoints(client):
    res = client.post(
        "/api/evaluations",
        json={
            "model": "Nexa Reasoner Pro",
            "template": "Explain {{topic}} including compliance controls.",
            "cases": [
                {"variables": {"topic": "SOC2 audit"}, "expected_keywords": ["soc2", "compliance"]},
                {"variables": {"topic": "Q3 Financial revenue"}, "expected_keywords": ["financial", "compliance"]},
            ],
        },
    )
    assert res.status_code == 201
    ev = res.get_json()["evaluation"]
    assert ev["test_cases_count"] == 2
    assert ev["passed_count"] == 2
    assert ev["avg_score"] >= 0.8

    listed = client.get("/api/evaluations")
    assert listed.status_code == 200
    assert len(listed.get_json()) >= 1
