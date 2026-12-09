"""Tests for HTTP security headers middleware."""


def test_security_headers_present_on_api_and_static_routes(client):
    for path in ("/", "/api/health"):
        res = client.get(path)
        assert res.status_code == 200
        assert res.headers.get("X-Content-Type-Options") == "nosniff"
        assert res.headers.get("X-Frame-Options") == "DENY"
        assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
        assert "default-src 'self'" in res.headers.get("Content-Security-Policy", "")
        assert res.headers.get("Permissions-Policy") == "camera=(), microphone=(), geolocation=()"


def test_sensitive_endpoints_disable_caching(client):
    for path in ("/api/keys", "/api/auth/me"):
        res = client.get(path)
        assert res.headers.get("Cache-Control") == "no-store"
