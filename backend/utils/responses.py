"""Standardized JSON API response helper utilities."""
from flask import g, jsonify


def ok(data=None, status_code: int = 200, meta: dict = None):
    """Return a JSON success response with optional metadata envelope."""
    if isinstance(data, dict):
        payload = dict(data)
        if meta:
            payload["meta"] = meta
        return jsonify(payload), status_code
    return jsonify({"data": data, "meta": meta or {}, "request_id": getattr(g, "request_id", None)}), status_code


def created(data: dict):
    """Return a 201 Created JSON response."""
    return jsonify(data), 201


def error_response(message: str, status_code: int = 400, code: str = "error"):
    """Return a structured error JSON response."""
    return jsonify({
        "error": message,
        "code": code,
        "status": status_code,
        "request_id": getattr(g, "request_id", None),
    }), status_code
