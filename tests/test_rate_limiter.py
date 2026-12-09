"""Unit and integration tests for sliding-window rate limiter middleware."""
from middleware.rate_limit import SlidingWindowRateLimiter, rate_limiter


def test_sliding_window_limiter_allows_and_blocks_and_recovers():
    limiter = SlidingWindowRateLimiter()
    allowed1, rem1, _ = limiter.check("client-a", limit=2, window_seconds=10, now=100.0)
    allowed2, rem2, _ = limiter.check("client-a", limit=2, window_seconds=10, now=102.0)
    allowed3, rem3, reset3 = limiter.check("client-a", limit=2, window_seconds=10, now=105.0)

    assert allowed1 is True and rem1 == 1
    assert allowed2 is True and rem2 == 0
    assert allowed3 is False and rem3 == 0 and reset3 >= 1

    # Different key is isolated
    other_ok, _, _ = limiter.check("client-b", limit=2, window_seconds=10, now=105.0)
    assert other_ok is True

    # After window slides past 100.0, slot opens
    recovered, _, _ = limiter.check("client-a", limit=2, window_seconds=10, now=111.0)
    assert recovered is True


def test_api_rate_limit_headers_and_429_enforcement(client):
    from app import app
    rate_limiter.reset()
    orig_max = app.config.get("RATE_LIMIT_MAX")
    app.config["RATE_LIMIT_MAX"] = 3
    try:
        for idx in range(3):
            res = client.get("/api/dashboard", headers={"X-User-Id": "rate_test_user"})
            assert res.status_code == 200
            assert res.headers["X-RateLimit-Limit"] == "3"
            assert res.headers["X-RateLimit-Remaining"] == str(2 - idx)

        blocked = client.get("/api/dashboard", headers={"X-User-Id": "rate_test_user"})
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
        assert blocked.get_json()["code"] == "rate_limited"

        status_res = client.get("/api/rate-limits/status", headers={"X-User-Id": "rate_other_user"})
        assert status_res.status_code == 200
        assert status_res.get_json()["stats"]["active_buckets"] >= 1
    finally:
        if orig_max is None:
            app.config.pop("RATE_LIMIT_MAX", None)
        else:
            app.config["RATE_LIMIT_MAX"] = orig_max
        rate_limiter.reset()
