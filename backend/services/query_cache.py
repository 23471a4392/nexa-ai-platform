"""Thread-safe LRU + TTL query cache with hit/miss metrics for RAG search."""
import threading
import time
from collections import OrderedDict
from typing import Any, Dict, Optional


class QueryTTLCache:
    """In-memory LRU cache with per-entry TTL expiration and hit-rate telemetry."""

    def __init__(self, maxsize: int = 256, ttl_seconds: float = 300.0):
        self.maxsize = max(1, int(maxsize))
        self.ttl_seconds = max(0.1, float(ttl_seconds))
        self._store: OrderedDict = OrderedDict()
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str, now: Optional[float] = None) -> Optional[Any]:
        ts = now if now is not None else time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self.misses += 1
                return None
            expires_at, value = entry
            if ts >= expires_at:
                del self._store[key]
                self.misses += 1
                return None
            self._store.move_to_end(key)
            self.hits += 1
            return value

    def set(self, key: str, value: Any, now: Optional[float] = None) -> None:
        ts = now if now is not None else time.monotonic()
        expires_at = ts + self.ttl_seconds
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = (expires_at, value)
            while len(self._store) > self.maxsize:
                self._store.popitem(last=False)

    def invalidate_all(self) -> int:
        with self._lock:
            count = len(self._store)
            self._store.clear()
            return count

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            total = self.hits + self.misses
            hit_rate = round(self.hits / total, 4) if total > 0 else 0.0
            return {
                "size": len(self._store),
                "maxsize": self.maxsize,
                "ttl_seconds": self.ttl_seconds,
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": hit_rate,
            }


rag_query_cache = QueryTTLCache(maxsize=256, ttl_seconds=300.0)
