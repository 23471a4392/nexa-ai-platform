"""Unit and integration tests for LRU + TTL query cache and invalidation."""
from services.query_cache import QueryTTLCache, rag_query_cache


def test_lru_eviction_and_ttl_expiration():
    cache = QueryTTLCache(maxsize=2, ttl_seconds=10.0)
    cache.set("k1", [1], now=100.0)
    cache.set("k2", [2], now=101.0)
    assert cache.get("k1", now=102.0) == [1]  # promotes k1, k2 is LRU
    cache.set("k3", [3], now=103.0)          # evicts k2
    assert cache.get("k2", now=104.0) is None
    assert cache.get("k3", now=115.0) is None  # expired after 10s
    stats = cache.stats()
    assert stats["hits"] == 1
    assert stats["misses"] == 2


def test_search_cache_hit_and_invalidation_on_document_create(client):
    rag_query_cache.invalidate_all()
    r1 = client.get("/api/documents/search?q=SOC2+compliance&top_k=2")
    assert r1.status_code == 200
    assert r1.get_json()["cached"] is False

    r2 = client.get("/api/documents/search?q=SOC2+compliance&top_k=2")
    assert r2.status_code == 200
    assert r2.get_json()["cached"] is True

    stats = client.get("/api/cache/stats").get_json()
    assert stats["hits"] >= 1

    # Adding a new document invalidates cache
    client.post("/api/documents", json={"name": "New_SOC2.md", "content": "SOC2 fresh compliance notes."})
    r3 = client.get("/api/documents/search?q=SOC2+compliance&top_k=2")
    assert r3.get_json()["cached"] is False
