"""GZip response compression and ETag/304 conditional caching middleware."""
from __future__ import annotations

import gzip
import hashlib
from flask import Flask, request

COMPRESSIBLE_PREFIXES = ("application/json", "text/html", "text/css", "text/plain", "text/csv", "application/javascript")
MIN_COMPRESS_BYTES = 512


def register_compression_middleware(app: Flask) -> None:
    """Attach ETag conditional caching and gzip compression after_request hooks."""

    @app.after_request
    def _apply_etag_and_gzip(response):
        if response.direct_passthrough or "event-stream" in (response.content_type or ""):
            return response
        if response.status_code != 200:
            return response

        body = response.get_data()
        if not body:
            return response

        if request.method == "GET" and not response.headers.get("ETag"):
            etag = f'W/"{hashlib.sha256(body).hexdigest()[:16]}"'
            response.headers["ETag"] = etag
            inm = request.headers.get("If-None-Match", "")
            if inm and (inm == etag or inm == "*"):
                response.set_data(b"")
                response.status_code = 304
                response.headers.pop("Content-Length", None)
                return response

        accepts = request.headers.get("Accept-Encoding", "").lower()
        ctype = (response.mimetype or "").lower()
        if (
            "gzip" in accepts
            and "Content-Encoding" not in response.headers
            and len(body) >= MIN_COMPRESS_BYTES
            and any(ctype.startswith(prefix) for prefix in COMPRESSIBLE_PREFIXES)
        ):
            compressed = gzip.compress(body, compresslevel=5)
            if len(compressed) < len(body):
                response.set_data(compressed)
                response.headers["Content-Encoding"] = "gzip"
                response.headers["Content-Length"] = str(len(compressed))
                vary = response.headers.get("Vary", "")
                if "Accept-Encoding" not in vary:
                    response.headers["Vary"] = f"{vary}, Accept-Encoding".strip(", ")

        return response
