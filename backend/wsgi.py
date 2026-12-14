"""Production WSGI entrypoint for NexaAI Platform."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app import app  # noqa: E402
from db import init_db  # noqa: E402

init_db()
application = app
