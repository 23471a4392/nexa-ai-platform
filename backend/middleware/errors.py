"""Structured JSON error handlers and domain exception hierarchy."""
from flask import g, jsonify, request
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    """Base application error serialized consistently as structured JSON."""

    def __init__(self, message: str, status_code: int = 400, code: str = "bad_request", details=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details

    def to_dict(self):
        payload = {
            "error": self.message,
            "code": self.code,
            "status": self.status_code,
            "request_id": getattr(g, "request_id", None),
        }
        if self.details is not None:
            payload["details"] = self.details
        return payload


def _build_error_payload(message: str, status_code: int, code: str):
    return jsonify({
        "error": message,
        "code": code,
        "status": status_code,
        "path": request.path,
        "request_id": getattr(g, "request_id", None),
    }), status_code


def register_error_handlers(app):
    """Register unified JSON error handlers on the Flask application."""

    @app.errorhandler(APIError)
    def handle_api_error(err: APIError):
        return jsonify(err.to_dict()), err.status_code

    @app.errorhandler(400)
    def handle_bad_request(err):
        return _build_error_payload(getattr(err, "description", "Bad request"), 400, "bad_request")

    @app.errorhandler(401)
    def handle_unauthorized(err):
        return _build_error_payload(getattr(err, "description", "Unauthorized"), 401, "unauthorized")

    @app.errorhandler(403)
    def handle_forbidden(err):
        return _build_error_payload(getattr(err, "description", "Forbidden"), 403, "forbidden")

    @app.errorhandler(404)
    def handle_not_found(err):
        return _build_error_payload("Resource not found", 404, "not_found")

    @app.errorhandler(405)
    def handle_method_not_allowed(err):
        return _build_error_payload("HTTP method not allowed on this endpoint", 405, "method_not_allowed")

    @app.errorhandler(429)
    def handle_rate_limited(err):
        return _build_error_payload(getattr(err, "description", "Rate limit exceeded"), 429, "rate_limited")

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        code_slug = (err.name or "http_error").lower().replace(" ", "_")
        return _build_error_payload(err.description or err.name, err.code or 500, code_slug)

    @app.errorhandler(Exception)
    def handle_unexpected_exception(err: Exception):
        app.logger.exception("Unhandled server error on %s: %s", request.path, err)
        return _build_error_payload("Internal server error", 500, "internal_server_error")
