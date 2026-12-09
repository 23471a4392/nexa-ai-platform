"""Request ID correlation and response timing middleware for NexaAI."""
import time
import uuid
from flask import g, request


def register_request_id_middleware(app):
    """Attach X-Request-ID tracking and X-Response-Time-Ms timing headers to every request."""

    @app.before_request
    def _assign_request_context():
        incoming_id = request.headers.get("X-Request-ID", "").strip()
        g.request_id = incoming_id[:64] if incoming_id else f"req_{uuid.uuid4().hex[:12]}"
        g.request_start_ns = time.perf_counter_ns()

    @app.after_request
    def _attach_trace_headers(response):
        req_id = getattr(g, "request_id", None)
        if req_id:
            response.headers["X-Request-ID"] = req_id
        start_ns = getattr(g, "request_start_ns", None)
        if start_ns is not None:
            elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response
