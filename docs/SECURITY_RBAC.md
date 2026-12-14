# NexaAI Security, Authentication & RBAC Architecture

## 1. Password Storage & Session Tokens

- **Password Hashing** (`backend/db.py`):
  - Uses salted **PBKDF2-HMAC-SHA256** (`PBKDF2_ITERATIONS = 200_000`) with a 16-byte random hex salt (`secrets.token_hex(16)`).
  - Legacy `LEGACY_SALT` SHA-256 hashes are automatically verified in constant time (`hmac.compare_digest`) and transparently upgraded on login (`needs_rehash()`).
- **Session Tokens** (`backend/services/token_service.py`):
  - Expiring HMAC-SHA256 signed tokens stored in `user_sessions` alongside client IP and User-Agent metadata.
  - Endpoints: `/api/auth/login`, `/api/auth/register`, `/api/auth/me`, `/api/auth/logout`, `/api/auth/sessions`, `/api/auth/revoke-all`.

## 2. Role-Based Access Control (RBAC) Matrix

Defined and enforced by `ROLE_PERMISSIONS` and `enforce_permission()` in `backend/services/rbac_service.py`:

| Role | Granted Permissions |
|---|---|
| `admin` | `documents:*`, `agents:*`, `prompts:*`, `keys:manage`, `tasks:read`, `tasks:assign`, `billing:manage`, `users:invite`, `audit:read`, `system:admin` |
| `engineer` | `documents:read`, `documents:write`, `agents:*`, `prompts:read`, `prompts:write`, `keys:manage`, `tasks:read` |
| `knowledge_manager` | `documents:read`, `documents:write`, `documents:delete`, `prompts:read`, `tasks:read` |
| `operator` | `documents:read`, `agents:read`, `agents:execute`, `tasks:read`, `tasks:assign`, `audit:read` |
| `member` | `documents:read`, `agents:read`, `prompts:read`, `tasks:read` |

Inspect live permissions at `GET /api/rbac/permissions`.

## 3. API Keys, Input Validation & HTTP Hardening

- **API Keys** (`backend/services/apikey_service.py`):
  - Secrets are hashed prior to persistence (`key_hash`), support expiration (`expires_at`), revocation (`revoked`), key rolling (`POST /api/keys/<id>/roll`), and capability verification (`POST /api/keys/verify`).
- **Validation & Guardrails**:
  - `backend/utils/validators.py` validates emails, password strength, enum fields, positive integers, and strips dangerous HTML/script patterns (`sanitize_text`).
  - `backend/services/guardrail_engine.py` evaluates prompt injection attempts before AI execution and chat completions (`POST /api/guardrails/check`).
- **HTTP Middleware**:
  - **Rate Limiting** (`backend/middleware/rate_limit.py`): Thread-safe `SlidingWindowRateLimiter` emitting `X-RateLimit-*` headers (`GET /api/rate-limits/status`).
  - **Security Headers** (`backend/middleware/security_headers.py`): Applies CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `no-store` caching headers on sensitive auth/key routes.
  - **Request IDs & Errors** (`backend/middleware/request_id.py`, `backend/middleware/errors.py`): Uniform JSON error schema (`APIError`) and correlation `X-Request-ID`.
