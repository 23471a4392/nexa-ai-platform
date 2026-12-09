"""Unit and integration tests for hybrid BM25 + semantic vector retriever."""
from services.retriever import compute_bm25_scores, hybrid_search


def test_bm25_scores_prioritize_matching_documents():
    corpus = [
        ["soc2", "compliance", "audit", "intrusion", "detection"],
        ["quarterly", "revenue", "financial", "arr", "expansion"],
    ]
    scores = compute_bm25_scores(["soc2", "audit"], corpus)
    assert scores[0] > scores[1]
    assert scores[0] == 1.0


def test_hybrid_search_ranks_relevant_document_with_citations(client):
    client.post(
        "/api/documents",
        json={
            "name": "Kubernetes_Runbook.md",
            "type": "Markdown",
            "content": "Kubernetes pod autoscaling uses HorizontalPodAutoscaler metrics and CPU thresholds.",
        },
    )
    res = client.get("/api/documents/search?q=HorizontalPodAutoscaler+autoscaling&top_k=3")
    assert res.status_code == 200
    data = res.get_json()
    assert data["count"] >= 1
    top_hit = data["results"][0]
    assert top_hit["document_name"] == "Kubernetes_Runbook.md"
    assert "[Kubernetes_Runbook.md#chunk-" in top_hit["citation"]
    assert top_hit["score"] > 0

    post_res = client.post("/api/documents/search", json={"query": "SOC2 audit", "type": "PDF", "top_k": 2})
    assert post_res.status_code == 200
    assert all(r["doc_type"] == "PDF" for r in post_res.get_json()["results"])


def test_hybrid_search_requires_query(client):
    res = client.get("/api/documents/search")
    assert res.status_code == 400
    assert hybrid_search("") == []
