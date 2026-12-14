"""
NexaAI Enterprise Database Layer
SQLite database manager with real relational schema, migrations, password hashing, and seed data.
"""
import sqlite3
import os
import hashlib
import hmac
import secrets
import json
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

DB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'database'))
DB_PATH = os.path.join(DB_DIR, 'nexa_platform.db')


def get_db_path() -> str:
    """Return active SQLite database path, honoring NEXA_DB_PATH override for isolated runs."""
    return os.environ.get('NEXA_DB_PATH') or DB_PATH


def get_db():
    """Open a configured SQLite connection with WAL journaling and busy timeout."""
    db_file = get_db_path()
    os.makedirs(os.path.dirname(os.path.abspath(db_file)), exist_ok=True)
    conn = sqlite3.connect(db_file, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def db_session():
    """Transactional context manager yielding a configured SQLite connection."""
    conn = get_db()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

PBKDF2_ITERATIONS = 200_000
LEGACY_SALT = "nexa_enterprise_salt_2026"


def hash_password(password: str) -> str:
    """Generate a salted PBKDF2-HMAC-SHA256 password hash."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"


def needs_rehash(hashed: str) -> bool:
    """Return True if stored password hash uses legacy format or outdated iterations."""
    if not hashed or not hashed.startswith("pbkdf2_sha256$"):
        return True
    try:
        _, iters, _, _ = hashed.split("$", 3)
        return int(iters) < PBKDF2_ITERATIONS
    except ValueError:
        return True


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against PBKDF2-HMAC-SHA256 or legacy SHA-256 hash using constant-time compare."""
    if not hashed:
        return False
    if hashed.startswith("pbkdf2_sha256$"):
        try:
            _, iters_str, salt, expected = hashed.split("$", 3)
            digest = hashlib.pbkdf2_hmac(
                'sha256',
                password.encode('utf-8'),
                salt.encode('utf-8'),
                int(iters_str),
            ).hex()
            return hmac.compare_digest(digest, expected)
        except (ValueError, TypeError):
            return False
    legacy_digest = hashlib.sha256((password + LEGACY_SALT).encode('utf-8')).hexdigest()
    return hmac.compare_digest(legacy_digest, hashed)

def init_db():
    """Create all tables and seed initial demo data."""
    conn = get_db()
    cur = conn.cursor()

    # 1. Users Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name TEXT NOT NULL,
            role TEXT NOT NULL, -- admin, engineer, knowledge_manager, operator, member
            role_title TEXT NOT NULL,
            initials TEXT NOT NULL,
            avatar_photo TEXT,
            workspace_id TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    # 2. Workspaces Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS workspaces (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            tier TEXT NOT NULL DEFAULT 'Pro',
            owner_id TEXT,
            token_limit INTEGER DEFAULT 500000,
            tokens_used INTEGER DEFAULT 184320,
            requests_count INTEGER DEFAULT 4821,
            active_users INTEGER DEFAULT 1284,
            plan_price REAL DEFAULT 49.00,
            created_at TEXT NOT NULL
        )
    ''')

    # 3. Documents Table (RAG Knowledge Base)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            user_id TEXT,
            name TEXT NOT NULL,
            doc_type TEXT NOT NULL,
            size_bytes TEXT NOT NULL,
            vectors_count INTEGER DEFAULT 0,
            chunks_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Indexed',
            content TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    # 4. Agents Table (Autonomous AI Workflows)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS agents (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            user_id TEXT,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            model TEXT NOT NULL,
            status TEXT DEFAULT 'Active',
            executions_count INTEGER DEFAULT 0,
            schedule TEXT DEFAULT 'On-Demand',
            system_prompt TEXT,
            tools_json TEXT,
            last_run TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    # 5. Prompts Table (Library & Templates)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS prompts (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            user_id TEXT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            template TEXT NOT NULL,
            variables_json TEXT,
            uses_count INTEGER DEFAULT 0,
            author_name TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    # 6. API Keys Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS api_keys (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            user_id TEXT,
            name TEXT NOT NULL,
            key_value TEXT NOT NULL,
            key_hash TEXT,
            prefix TEXT NOT NULL,
            env TEXT NOT NULL DEFAULT 'Production',
            scope TEXT NOT NULL DEFAULT 'Full Access',
            expires_at TEXT,
            revoked INTEGER DEFAULT 0,
            last_used TEXT,
            created_at TEXT NOT NULL
        )
    ''')
    cur.execute('PRAGMA table_info(api_keys)')
    existing_key_cols = {row[1] for row in cur.fetchall()}
    if 'key_hash' not in existing_key_cols:
        cur.execute('ALTER TABLE api_keys ADD COLUMN key_hash TEXT')
    if 'expires_at' not in existing_key_cols:
        cur.execute('ALTER TABLE api_keys ADD COLUMN expires_at TEXT')
    if 'revoked' not in existing_key_cols:
        cur.execute('ALTER TABLE api_keys ADD COLUMN revoked INTEGER DEFAULT 0')

    # 7. Tasks Table (Role-Based Work Assignment)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            title TEXT NOT NULL,
            description TEXT,
            assigned_to_user_id TEXT,
            created_by_user_id TEXT,
            target_role TEXT,
            priority TEXT DEFAULT 'Medium', -- Low, Medium, High, Critical
            status TEXT DEFAULT 'Pending', -- Pending, In Progress, Completed, Approved
            related_entity_type TEXT,
            related_entity_id TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    ''')

    # 8. Chats Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS chats (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            user_id TEXT,
            title TEXT NOT NULL,
            model TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    ''')

    # 9. Messages Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            chat_id TEXT NOT NULL,
            sender TEXT NOT NULL, -- user, ai
            text TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (chat_id) REFERENCES chats (id) ON DELETE CASCADE
        )
    ''')

    # 10. Notifications Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            recipient_id TEXT, -- user_id or 'all'
            sender_id TEXT,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            notif_type TEXT DEFAULT 'info', -- info, success, warning, danger
            is_read INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    ''')

    # 11. Invoices Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            invoice_date TEXT NOT NULL,
            amount TEXT NOT NULL,
            status TEXT DEFAULT 'Paid',
            plan_tier TEXT NOT NULL
        )
    ''')

    # 12. Audit Logs Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            user_id TEXT,
            user_name TEXT,
            action TEXT NOT NULL,
            details TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    # 13. User Sessions Table (Persistent HMAC Session Store)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS user_sessions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            token_hash TEXT UNIQUE NOT NULL,
            expires_at TEXT NOT NULL,
            revoked INTEGER DEFAULT 0,
            ip_address TEXT,
            user_agent TEXT,
            created_at TEXT NOT NULL
        )
    ''')

    conn.commit()

    # --- Seed Initial Data if empty ---
    cur.execute('SELECT COUNT(*) FROM users')
    if cur.fetchone()[0] == 0:
        seed_default_data(conn)

    from migrations import run_migrations
    run_migrations(conn)

    conn.close()

def seed_default_data(conn):
    cur = conn.cursor()
    now = datetime.now(timezone.utc).isoformat()

    # Workspace
    ws_id = 'ws_enterprise_1'
    cur.execute('''
        INSERT INTO workspaces (id, name, tier, owner_id, token_limit, tokens_used, requests_count, active_users, plan_price, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (ws_id, 'Nexa Enterprise Workspace', 'Pro', 'u_admin', 500000, 184320, 4821, 1284, 49.00, now))

    # Real human photo stock URLs
    photos = {
        'admin': 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80',
        'engineer': 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=150&auto=format&fit=crop&q=80',
        'knowledge_manager': 'https://images.unsplash.com/photo-1580489944761-15a19d654956?w=150&auto=format&fit=crop&q=80',
        'operator': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80',
        'member': 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80'
    }

    # 5 Seed Users for all 5 Roles
    seed_users = [
        ('u_admin', 'admin@nexa.ai', hash_password('admin123'), 'Nagaphani Sree', 'admin', 'Platform Administrator', 'NS', photos['admin'], ws_id, now),
        ('u_engineer', 'engineer@nexa.ai', hash_password('engineer123'), 'Sarah Chen', 'engineer', 'Staff AI Systems Engineer', 'SC', photos['engineer'], ws_id, now),
        ('u_km', 'knowledge@nexa.ai', hash_password('knowledge123'), 'Elena Rostova', 'knowledge_manager', 'Knowledge & RAG Specialist', 'ER', photos['knowledge_manager'], ws_id, now),
        ('u_operator', 'operator@nexa.ai', hash_password('operator123'), 'Marcus Vance', 'operator', 'Operations & Support Lead', 'MV', photos['operator'], ws_id, now),
        ('u_member', 'member@nexa.ai', hash_password('member123'), 'David Kim', 'member', 'Enterprise Solutions Analyst', 'DK', photos['member'], ws_id, now)
    ]

    cur.executemany('''
        INSERT INTO users (id, email, password_hash, name, role, role_title, initials, avatar_photo, workspace_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', seed_users)

    # Seed Documents
    docs = [
        ('doc_1', ws_id, 'u_km', 'Q3_Financial_Analysis.pdf', 'PDF', '2.4 MB', 1420, 85, 'Indexed', 'Executive Summary: Q3 performance showed 18.4% top-line revenue expansion with gross margins remaining robust at 78.2%. Enterprise ARR increased across North American and APAC regions with retention at 99.2%.', now),
        ('doc_2', ws_id, 'u_km', 'Security_Compliance_SOC2.pdf', 'PDF', '1.8 MB', 980, 62, 'Indexed', 'SOC2 Type II Audit Report: Continuous monitoring, automated intrusion detection, and role-based access control (RBAC) verified with zero critical findings.', now),
        ('doc_3', ws_id, 'u_km', 'API_Architecture_Spec.md', 'Markdown', '640 KB', 520, 34, 'Indexed', 'REST & GraphQL Specification: Endpoints for chat completions, vector embeddings, streaming tokens, asynchronous task queue, and agent execution triggers.', now),
        ('doc_4', ws_id, 'u_km', 'Customer_Support_FAQ.txt', 'TXT', '320 KB', 310, 19, 'Indexed', 'Customer Operations Knowledge: Standard operating procedures, tier-1 escalation pathways, SLA commitments (1-hour response), and common troubleshooting guides.', now)
    ]
    cur.executemany('''
        INSERT INTO documents (id, workspace_id, user_id, name, doc_type, size_bytes, vectors_count, chunks_count, status, content, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', docs)

    # Seed Agents
    agents = [
        ('agent_1', ws_id, 'u_engineer', 'RAG Knowledge Copilot', 'Document Intelligence', 'Nexa Reasoner Pro', 'Active', 1428, 'On-Demand', 'You are an expert enterprise research assistant. Search indexed company documents and provide concise, fact-checked answers with precise citations.', json.dumps(['Document Retrieval', 'Web Search', 'Vector Store']), '10 mins ago', now),
        ('agent_2', ws_id, 'u_engineer', 'Code Reviewer & Security Auditor', 'Engineering', 'Nexa Code Specialist', 'Active', 842, 'Daily (02:00 UTC)', 'Inspect code pull requests for potential security vulnerabilities, performance bottlenecks, and adherence to clean architecture principles.', json.dumps(['Code Sandbox', 'Git Integration', 'Syntax Parser']), '1 hour ago', now),
        ('agent_3', ws_id, 'u_operator', 'Customer Support Auto-Responder', 'Operations', 'Nexa Flash 2.0', 'Paused', 2550, 'Continuous', 'Draft empathetic, accurate resolution steps for customer tickets utilizing the support knowledge base.', json.dumps(['Zendesk Webhook', 'Document Retrieval']), '2 days ago', now)
    ]
    cur.executemany('''
        INSERT INTO agents (id, workspace_id, user_id, name, role, model, status, executions_count, schedule, system_prompt, tools_json, last_run, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', agents)

    # Seed Prompts
    prompts = [
        ('prompt_1', ws_id, 'u_engineer', 'Executive Document Summarizer', 'RAG', 'You are an executive chief of staff. Review the following document and synthesize a 3-bullet summary focused on key outcomes, risk factors, and recommended action items.\n\nDocument text:\n{{document_content}}\n\nFocus Area:\n{{focus_area}}', json.dumps(['document_content', 'focus_area']), 894, 'Nagaphani Sree', now),
        ('prompt_2', ws_id, 'u_engineer', 'Python REST API Generator', 'Coding', 'Write a production-grade Python Flask/FastAPI endpoint implementing {{feature_name}} with request validation, structured JSON responses, and error handling.\n\nRequirements:\n{{requirements}}', json.dumps(['feature_name', 'requirements']), 612, 'Sarah Chen', now),
        ('prompt_3', ws_id, 'u_operator', 'Customer Escalation Resolver', 'Support', 'Draft a professional resolution email to customer {{customer_name}} regarding their issue {{issue_description}}. Acknowledge the impact and provide concrete resolution steps.', json.dumps(['customer_name', 'issue_description']), 420, 'Marcus Vance', now)
    ]
    cur.executemany('''
        INSERT INTO prompts (id, workspace_id, user_id, title, category, template, variables_json, uses_count, author_name, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', prompts)

    # Seed API Keys
    keys = [
        ('key_1', ws_id, 'u_admin', 'Production Gateway Key', 'nx_live_8f7b2a91c0e34f8281a7b', 'nx_live_••••••••81a7', 'Production', 'Full Access', '2 mins ago', now),
        ('key_2', ws_id, 'u_engineer', 'Staging Integration Key', 'nx_test_3c92e811d0449a7165e2b', 'nx_test_••••••••65e2', 'Staging', 'Read & Index Only', '1 hour ago', now)
    ]
    cur.executemany('''
        INSERT INTO api_keys (id, workspace_id, user_id, name, key_value, prefix, env, scope, last_used, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', keys)

    # Seed Tasks (Role-based Work Assignments)
    tasks = [
        ('task_1', ws_id, 'Evaluate Reasoning Benchmark on Code v4', 'Run benchmark test on new fine-tuned model against Python code syntax.', 'u_engineer', 'u_admin', 'engineer', 'High', 'In Progress', 'agent', 'agent_2', now, now),
        ('task_2', ws_id, 'Ingest Q4 Compliance & Policy Docs', 'Upload and vector-embed the newly released Q4 GDPR and SOC2 compliance guides.', 'u_km', 'u_admin', 'knowledge_manager', 'Medium', 'Pending', 'document', 'doc_2', now, now),
        ('task_3', ws_id, 'Audit Latency Anomaly on /api/chat Endpoint', 'Investigate P99 latency spike observed during peak hours.', 'u_operator', 'u_admin', 'operator', 'Critical', 'Pending', 'endpoint', 'chat', now, now),
        ('task_4', ws_id, 'Synthesize Market Intelligence Report', 'Query indexed financial documents for quarterly growth analysis.', 'u_member', 'u_operator', 'member', 'Low', 'Completed', 'chat', 'chat_1', now, now)
    ]
    cur.executemany('''
        INSERT INTO tasks (id, workspace_id, title, description, assigned_to_user_id, created_by_user_id, target_role, priority, status, related_entity_type, related_entity_id, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', tasks)

    # Seed Chats & Messages
    cur.execute('''
        INSERT INTO chats (id, workspace_id, user_id, title, model, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', ('chat_1', ws_id, 'u_admin', 'Enterprise Architecture & Scalability', 'Nexa Reasoner Pro', now, now))

    msgs = [
        ('m1', 'chat_1', 'ai', 'Hello! I am your NexaAI Enterprise Copilot. How can I assist you with your platform architecture, document RAG, or autonomous agents today?', now),
        ('m2', 'chat_1', 'user', 'Can you summarize how our RAG pipeline handles document chunking and vector indexing?', now),
        ('m3', 'chat_1', 'ai', 'Here is how the NexaAI Document Intelligence pipeline operates:\n\n1. **Extraction & Normalization**: Ingests PDF, DOCX, TXT, and Markdown files.\n2. **Semantic Chunking**: Splits content into 512-token segments with 64-token sliding overlap.\n3. **Dense Embeddings**: Generates 1536-dimensional embeddings with sub-50ms vector indexing.\n4. **Hybrid Search**: Combines BM25 keyword matching and cosine semantic similarity.', now)
    ]
    cur.executemany('''
        INSERT INTO messages (id, chat_id, sender, text, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', msgs)

    # Seed Invoices
    invoices = [
        ('INV-2026-08', ws_id, 'Aug 01, 2026', '$37.42', 'Paid', 'Pro Tier'),
        ('INV-2026-07', ws_id, 'Jul 01, 2026', '$34.10', 'Paid', 'Pro Tier'),
        ('INV-2026-06', ws_id, 'Jun 01, 2026', '$29.85', 'Paid', 'Pro Tier')
    ]
    cur.executemany('''
        INSERT INTO invoices (id, workspace_id, invoice_date, amount, status, plan_tier)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', invoices)

    # Seed Notifications
    notifs = [
        ('n1', ws_id, 'u_admin', 'u_km', 'Document Indexed', 'Q3_Financial_Analysis.pdf embeddings generated.', 'success', 0, now),
        ('n2', ws_id, 'u_engineer', 'u_admin', 'New Task Assigned', 'Evaluate Reasoning Benchmark on Code v4 assigned to you.', 'info', 0, now),
        ('n3', ws_id, 'all', 'u_operator', 'System Operational', 'All US-East clusters operating at 99.99% availability.', 'info', 1, now)
    ]
    cur.executemany('''
        INSERT INTO notifications (id, workspace_id, recipient_id, sender_id, title, message, notif_type, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', notifs)

    # Seed Audit Logs
    audit = [
        ('a1', ws_id, 'u_km', 'Elena Rostova', 'DOCUMENT_INDEX', 'Indexed Q3_Financial_Analysis.pdf (1,420 vectors)', now),
        ('a2', ws_id, 'u_engineer', 'Sarah Chen', 'AGENT_DEPLOY', 'Deployed agent Code Reviewer & Security Auditor', now),
        ('a3', ws_id, 'u_admin', 'Nagaphani Sree', 'APIKEY_CREATE', 'Created Production Gateway Key', now)
    ]
    cur.executemany('''
        INSERT INTO audit_logs (id, workspace_id, user_id, user_name, action, details, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', audit)

    conn.commit()

if __name__ == '__main__':
    init_db()
    print(f"Database initialized and seeded successfully at: {DB_PATH}")
