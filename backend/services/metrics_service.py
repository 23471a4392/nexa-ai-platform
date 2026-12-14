"""Prometheus-compatible metrics collector and HTTP latency histogram service."""
import threading
import time
from collections import Counter
from typing import Dict, List
from flask import g, request

from db import get_db
from services.query_cache import rag_query_cache

LATENCY_BUCKETS = (0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5)


class MetricsCollector:
    """Thread-safe in-memory HTTP counter and latency histogram collector."""

    def __init__(self):
        self._lock = threading.Lock()
        self.status_counts: Counter = Counter()
        self.method_counts: Counter = Counter()
        self.latency_sum: float = 0.0
        self.latency_count: int = 0
        self.bucket_counts: Dict[float, int] = {b: 0 for b in LATENCY_BUCKETS}

    def observe(self, method: str, status_code: int, duration_seconds: float) -> None:
        with self._lock:
            self.status_counts[str(status_code)] += 1
            self.method_counts[method.upper()] += 1
            self.latency_sum += max(0.0, duration_seconds)
            self.latency_count += 1
            for bound in LATENCY_BUCKETS:
                if duration_seconds <= bound:
                    self.bucket_counts[bound] += 1

    def snapshot(self) -> Dict[str, object]:
        with self._lock:
            avg_ms = round((self.latency_sum / self.latency_count) * 1000.0, 2) if self.latency_count else 0.0
            return {
                "total_requests": self.latency_count,
                "avg_latency_ms": avg_ms,
                "status_counts": dict(self.status_counts),
                "method_counts": dict(self.method_counts),
                "latency_buckets": {str(k): v for k, v in self.bucket_counts.items()},
                "latency_sum_seconds": round(self.latency_sum, 6),
            }


metrics_collector = MetricsCollector()


def register_metrics_middleware(app):
    """Record HTTP request counts and duration histograms into metrics_collector."""

    @app.after_request
    def _record_request_metrics(response):
        start_ns = getattr(g, "request_start_ns", None)
        duration_sec = ((time.perf_counter_ns() - start_ns) / 1_000_000_000.0) if start_ns is not None else 0.0
        metrics_collector.observe(request.method, response.status_code, duration_sec)
        return response


def render_prometheus_text() -> str:
    """Render platform and HTTP metrics in Prometheus text exposition format."""
    snap = metrics_collector.snapshot()
    cache = rag_query_cache.stats()

    conn = get_db()
    cur = conn.cursor()
    doc_cnt = cur.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    agent_cnt = cur.execute("SELECT COUNT(*) FROM agents").fetchone()[0]
    user_cnt = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    ws = cur.execute("SELECT tokens_used, requests_count FROM workspaces WHERE id = 'ws_enterprise_1'").fetchone()
    conn.close()

    tokens_used = ws["tokens_used"] if ws else 0
    lines: List[str] = [
        "# HELP nexa_http_requests_total Total HTTP requests handled by status code",
        "# TYPE nexa_http_requests_total counter",
    ]
    for status, count in sorted(snap["status_counts"].items()):
        lines.append(f'nexa_http_requests_total{{status="{status}"}} {count}')

    lines.extend([
        "# HELP nexa_http_request_duration_seconds HTTP request duration histogram",
        "# TYPE nexa_http_request_duration_seconds histogram",
    ])
    for bound, count in snap["latency_buckets"].items():
        lines.append(f'nexa_http_request_duration_seconds_bucket{{le="{bound}"}} {count}')
    lines.append(f'nexa_http_request_duration_seconds_bucket{{le="+Inf"}} {snap["total_requests"]}')
    lines.append(f'nexa_http_request_duration_seconds_sum {snap["latency_sum_seconds"]}')
    lines.append(f'nexa_http_request_duration_seconds_count {snap["total_requests"]}')

    lines.extend([
        "# HELP nexa_documents_total Total indexed RAG documents",
        "# TYPE nexa_documents_total gauge",
        f"nexa_documents_total {doc_cnt}",
        "# HELP nexa_agents_total Total configured AI agents",
        "# TYPE nexa_agents_total gauge",
        f"nexa_agents_total {agent_cnt}",
        "# HELP nexa_users_total Total registered users",
        "# TYPE nexa_users_total gauge",
        f"nexa_users_total {user_cnt}",
        "# HELP nexa_tokens_used_total Workspace tokens consumed",
        "# TYPE nexa_tokens_used_total counter",
        f"nexa_tokens_used_total {tokens_used}",
        "# HELP nexa_rag_cache_hits_total RAG query cache hits",
        "# TYPE nexa_rag_cache_hits_total counter",
        f"nexa_rag_cache_hits_total {cache['hits']}",
    ])
    return "\n".join(lines) + "\n"
