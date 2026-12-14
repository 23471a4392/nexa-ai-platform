# NexaAI Enterprise AI Platform

Full-stack enterprise AI orchestration, RAG knowledge intelligence, autonomous agent workflow studio, multi-role SaaS portal, and observability platform built on **Python / Flask 3**, **SQLite (WAL mode)**, and **Vanilla JS / HTML5 / CSS3**.

---

## Core Capabilities

- **Modular Backend Architecture (`backend/blueprints/`)**: Application factory (`backend/app.py`) registering 11 domain blueprints across 146 REST & streaming SSE endpoints (`auth_bp`, `users_teams_bp`, `documents_rag_bp`, `agents_workflows_bp`, `prompts_evals_bp`, `chats_inference_bp`, `tasks_notifications_bp`, `billing_quotas_bp`, `analytics_audit_bp`, `webhooks_jobs_plugins_bp`, `system_admin_bp`).
- **RAG Knowledge Engine**: Token-aware overlapping chunker (`chunk_text`), blake2b 128-dim hashed vector embeddings, hybrid BM25 + cosine search (`POST /api/documents/search`), multi-format upload (`PDF`/`JSON`/`CSV`/`HTML`/`MD`/`TXT`), PII redaction, prompt-injection guardrails, knowledge graph extraction, and LRU+TTL query cache.
- **Autonomous Agents & Workflows**: AST-safe sandboxed tool runtime (`calculator`, `doc_search`, `json_validator`, `time_utc`, `text_stats`), persistent agent run logs, agent edit/cloning, and Kahn's topological sort multi-step workflow DAG executor.
- **Prompts, Evals & Models**: Template variable extraction (`{{var|default}}`), version history + diffs, automated benchmark scoring, model registry + cost estimator, and quota-enforced inference router.
- **Enterprise Governance & Security**: Salted PBKDF2-HMAC-SHA256 (`200,000` iterations), expiring HMAC-SHA256 session tokens, hashed/scoped API keys, 5-role RBAC permission matrix (`admin`, `engineer`, `knowledge_manager`, `operator`, `member`), sliding-window rate limiter, security headers, SHA-256 verified backups, Prometheus `/metrics`, and OpenAPI 3.0.3 (`/api/openapi.json` & `/api/docs`).
- **Role-Aware Interactive Frontend (`frontend/`)**: Public landing page with live RAG inference playground & contact persistence, 5 interactive role workspaces, Spotlight `Ctrl+K` unified search, real-time SSE notification drawer, accessibility skip-links & ARIA focus management, and transient API retry resilience.

---

## Quick Start

### 1. Local Development

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env

# Run backend + frontend together on port 8000
python backend/app.py
```

Open **http://localhost:8000** for the web portal and **http://localhost:8000/api/docs** for interactive OpenAPI documentation.

### 2. CLI & Quality Gates

```bash
python scripts/nexa_cli.py migrate     # Apply all SQLite schema migrations
python scripts/nexa_cli.py routes      # Inspect all registered Flask endpoints
python scripts/nexa_cli.py health      # View diagnostics telemetry
python scripts/nexa_cli.py backup      # Export SHA-256 signed workspace snapshot
python scripts/quality_gate.py         # Run Python AST/bytecode, JS syntax & route checks
python scripts/loc_report.py           # Generate source LOC breakdown
```

### 3. Running Tests

```bash
python -m pytest tests/ -v
```

### 4. Containerized Production Deployment

```bash
cd docker
docker compose up -d --build
```

Uses hardened non-root Docker image + Gunicorn WSGI (`backend/wsgi.py`) + `/api/health` healthcheck + persistent `nexa_db` SQLite WAL volume.

---

## Documentation Index

- [RAG & Document Intelligence Pipeline](docs/RAG_PIPELINE.md)
- [Security, Authentication & RBAC Matrix](docs/SECURITY_RBAC.md)
- [Production Deployment & Operations Runbook](docs/DEPLOYMENT_RUNBOOK.md)
- [Execution Progress & Engineering Log](PROJECT_EXECUTION_TRACKER.md)
