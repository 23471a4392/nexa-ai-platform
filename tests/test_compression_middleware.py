"""Tests for GZip compression and ETag / 304 Not Modified middleware."""
import gzip
import json


def test_gzip_compression_and_etag_on_openapi(client):
    res = client.get("/api/openapi.json", headers={"Accept-Encoding": "gzip"})
    assert res.status_code == 200
    assert res.headers.get("Content-Encoding") == "gzip"
    assert "ETag" in res.headers

    decoded = json.loads(gzip.decompress(res.data).decode("utf-8"))
    assert decoded["openapi"] == "3.0.3"

    etag = res.headers["ETag"]
    res_304 = client.get("/api/openapi.json", headers={"If-None-Match": etag})
    assert res_304.status_code == 304


def test_small_health_payload_not_compressed(client):
    res = client.get("/api/health", headers={"Accept-Encoding": "gzip"})
    assert res.status_code == 200
    assert res.headers.get("Content-Encoding") is None
