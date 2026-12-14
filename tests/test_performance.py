"""Performance, RAG caching, and SQLite WAL concurrency stress tests."""
import time
from concurrent.futures import ThreadPoolExecutor


def test_rag_chunking_and_embedding_throughput():
    from services.chunker import chunk_text
    from services.embedder import embed_text

    sample = ("NexaAI distributed enterprise vector intelligence retrieves grounded evidence cleanly. " * 120).strip()
    start = time.perf_counter()
    chunks = chunk_text(sample, chunk_size=120, overlap=24)
    vectors = [embed_text(c["content"]) for c in chunks]
    elapsed = time.perf_counter() - start

    assert len(chunks) >= 5
    assert len(vectors) == len(chunks)
    assert elapsed < 2.0


def test_rag_search_query_cache_hit(client):
    first = client.post("/api/documents/search", json={"query": "NexaAI security compliance", "top_k": 3})
    assert first.status_code == 200
    second = client.post("/api/documents/search", json={"query": "NexaAI security compliance", "top_k": 3})
    assert second.status_code == 200
    assert second.get_json()["cached"] is True


def test_sqlite_wal_concurrent_reads_and_writes():
    from db import db_session

    def worker(idx: int) -> str:
        with db_session() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO workspace_settings (workspace_id, settings_json, updated_by, updated_at) VALUES (?, ?, ?, ?)",
                (f"ws_conc_{idx}", '{"ok": true}', "perf_worker", "2026-12-14T00:00:00Z"),
            )
            row = conn.execute("SELECT COUNT(*) FROM documents").fetchone()
            return str(row[0])

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(worker, range(12)))
    assert len(results) == 12


def test_health_and_dashboard_burst_latency(client):
    start = time.perf_counter()
    for _ in range(25):
        res = client.get("/api/health")
        assert res.status_code == 200
    elapsed = time.perf_counter() - start
    assert elapsed < 2.5
