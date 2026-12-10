"""Pytest fixtures providing isolated temporary SQLite database per test session."""
import os
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session", autouse=True)
def isolated_test_db(tmp_path_factory):
    """Route all database calls during pytest to a fresh temporary SQLite file."""
    db_dir = tmp_path_factory.mktemp("nexa_db")
    db_file = db_dir / "test_nexa_platform.db"
    os.environ["NEXA_DB_PATH"] = str(db_file)

    from db import init_db
    init_db()
    yield db_file
    os.environ.pop("NEXA_DB_PATH", None)


@pytest.fixture(autouse=True)
def reset_rate_limiter_between_tests():
    """Keep sliding-window rate limiter buckets isolated per test case."""
    from middleware.rate_limit import rate_limiter
    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest.fixture()
def client():
    """Provide a Flask test client backed by the isolated test database."""
    from app import app
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client
