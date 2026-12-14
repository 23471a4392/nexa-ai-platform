"""Dynamic OpenAPI 3.0.3 specification builder and Swagger UI HTML generator."""
from __future__ import annotations

import re
from typing import Any, Dict, List

from flask import Flask

PARAM_RE = re.compile(r"<(?:[^:>]+:)?([^>]+)>")


def build_openapi_spec(flask_app: Flask, version: str = "2.5.0") -> Dict[str, Any]:
    """Build an OpenAPI 3.0.3 specification from all registered Flask routes."""
    paths: Dict[str, Dict[str, Any]] = {}

    for rule in sorted(flask_app.url_map.iter_rules(), key=lambda r: r.rule):
        if rule.endpoint == "static" or (not rule.rule.startswith("/api") and rule.rule != "/metrics"):
            continue

        oa_path = PARAM_RE.sub(r"{\1}", rule.rule)
        path_params: List[Dict[str, Any]] = [
            {"name": match.group(1), "in": "path", "required": True, "schema": {"type": "string"}}
            for match in PARAM_RE.finditer(rule.rule)
        ]

        view_fn = flask_app.view_functions.get(rule.endpoint)
        summary = (view_fn.__doc__ or rule.endpoint.replace("_", " ").title()).strip().splitlines()[0]
        tag = rule.endpoint.split(".")[0].replace("_bp", "").replace("_", " ").title() if "." in rule.endpoint else "Core"

        path_item = paths.setdefault(oa_path, {})
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            op: Dict[str, Any] = {
                "tags": [tag],
                "summary": summary,
                "operationId": f"{rule.endpoint.replace('.', '_')}_{method.lower()}",
                "responses": {
                    "200": {"description": "Successful JSON response"},
                    "400": {"description": "Validation or client request error"},
                    "401": {"description": "Authentication required"},
                },
            }
            if path_params:
                op["parameters"] = path_params
            path_item[method.lower()] = op

    return {
        "openapi": "3.0.3",
        "info": {
            "title": "NexaAI Enterprise Platform API",
            "version": version,
            "description": "Production REST API covering RAG Knowledge Intelligence, Autonomous Agents, Workflows, Prompts, Billing, RBAC, Webhooks, and Observability.",
        },
        "servers": [{"url": "/", "description": "Active Server"}],
        "components": {
            "securitySchemes": {
                "BearerAuth": {"type": "http", "scheme": "bearer"},
                "ApiKeyAuth": {"type": "apiKey", "in": "header", "name": "X-API-Key"},
            }
        },
        "paths": paths,
    }


def render_docs_html(spec_url: str = "/api/openapi.json") -> str:
    """Return lightweight interactive API Documentation HTML page."""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>NexaAI API Reference (OpenAPI 3.0)</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css">
</head>
<body style="margin:0;">
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function() {{
      if (window.SwaggerUIBundle) {{
        window.SwaggerUIBundle({{ url: "{spec_url}", dom_id: "#swagger-ui" }});
      }}
    }};
  </script>
</body>
</html>"""
