# NexaAI Production Deployment & Operations Runbook

## 1. Environment Preparation

Copy `.env.example` to `.env` and supply production configuration:

```bash
cp .env.example .env
# Set a strong random secret (never commit .env to git)
export NEXA_TOKEN_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

Supported variables:
- `NEXA_ENV`: `production` or `development`
- `PORT`: HTTP port exposed by Gunicorn (default `8000`)
- `NEXA_DB_PATH`: Absolute or relative path to the SQLite WAL database
- `NEXA_TOKEN_SECRET`: HMAC-SHA256 signing key for session tokens
- `RATE_LIMIT_ENABLED` / `RATE_LIMIT_MAX`: Sliding-window API throttling configuration

## 2. Containerized Deployment (Docker & Compose)

Build and launch the hardened non-root container (`nexa` user, Gunicorn WSGI, `/api/health` healthcheck, persistent `nexa_db` volume):

```bash
cd docker
docker compose up -d --build
docker compose ps
```

The production WSGI entrypoint is `backend/wsgi.py` (`wsgi:application`), invoked via:

```bash
gunicorn --chdir /app/backend --bind 0.0.0.0:8000 --workers 2 --threads 4 wsgi:application
```

## 3. Database Initialization, WAL & Migrations

1. SQLite runs in WAL mode (`PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL`, `PRAGMA foreign_keys=ON`).
2. Run idempotent migrations (`0001` through `0018`):

```bash
python scripts/nexa_cli.py migrate
```

3. Verify schema state over HTTP: `GET /api/system/migrations`.

## 4. Backups & Integrity Verification

Create an offline SHA-256 signed workspace snapshot via CLI or Admin API:

```bash
python scripts/nexa_cli.py backup --out backup_snapshot.json
```

Verify snapshot integrity prior to restoration using `POST /api/admin/backup/verify`.

## 5. Observability & Incident Checks

- **Health Probes**: `GET /api/health`, `GET /api/health/extended`, `GET /api/system/diagnostics`
- **Prometheus Metrics**: Scrape `GET /metrics` (or inspect JSON at `GET /api/metrics/summary`)
- **OpenAPI Reference**: `GET /api/openapi.json` and `GET /api/docs`
- **Pre-Deploy Verification**:

```bash
python scripts/quality_gate.py
python -m pytest tests/ -v
```
