"""HTTP security headers middleware for NexaAI."""
from flask import request


DEFAULT_CSP = (
    "default-src 'self'; "
    "img-src 'self' data: https://images.unsplash.com; "
    "style-src 'self' 'unsafe-inline'; "
    "script-src 'self' 'unsafe-inline'; "
    "connect-src 'self'"
)


def register_security_headers_middleware(app):
    """Attach standard browser and API security headers to every HTTP response."""

    @app.after_request
    def _apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("X-XSS-Protection", "1; mode=block")
        response.headers.setdefault("Content-Security-Policy", app.config.get("CSP_POLICY", DEFAULT_CSP))

        if request.path.startswith("/api/auth") or request.path.startswith("/api/keys"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response
