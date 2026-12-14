"""
NexaAI Enterprise Platform - Full-Stack REST API & Real-time Server
Application factory wiring middleware, static assets, and modular Flask Blueprints.
"""
import os
import sys

from flask import Flask, abort, send_from_directory
from flask_cors import CORS

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(__file__))

from blueprints import ALL_BLUEPRINTS
from core_helpers import SESSIONS  # Re-exported for compatibility with session tests
from db import init_db
from middleware.errors import register_error_handlers
from middleware.rate_limit import register_rate_limit_middleware
from middleware.request_id import register_request_id_middleware
from middleware.security_headers import register_security_headers_middleware
from middleware.compression import register_compression_middleware
from services.metrics_service import register_metrics_middleware

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app)
register_request_id_middleware(app)
register_rate_limit_middleware(app)
register_security_headers_middleware(app)
register_compression_middleware(app)
register_metrics_middleware(app)
register_error_handlers(app)

for bp in ALL_BLUEPRINTS:
    app.register_blueprint(bp)


@app.route('/')
def serve_index():
    return send_from_directory(FRONTEND_DIR, 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    if path == 'api' or path.startswith('api/'):
        abort(404)
    return send_from_directory(FRONTEND_DIR, path)


@app.route('/favicon.ico')
def favicon():
    return ('', 204)


if __name__ == '__main__':
    init_db()
    print("Starting NexaAI Full-Stack REST API Server on http://0.0.0.0:8000")
    app.run(host='0.0.0.0', port=8000, debug=False, threaded=True)
