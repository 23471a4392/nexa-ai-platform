"""Versioned SQLite schema migration runner for NexaAI."""
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional, Tuple

from db import get_db

MigrationStep = Tuple[str, str, Callable]


def _ensure_migrations_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )


def _m0001_core_indexes(cur) -> None:
    cur.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks(assigned_to_user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_messages_chat ON messages(chat_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_notifications_recipient ON notifications(recipient_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id)")


def _m0002_document_chunks_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS document_chunks (
            id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            content TEXT NOT NULL,
            token_count INTEGER DEFAULT 0,
            embedding_json TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_doc_chunks_doc ON document_chunks(document_id)")


def _m0003_document_tags_and_version(cur) -> None:
    cur.execute("PRAGMA table_info(documents)")
    cols = {row[1] for row in cur.fetchall()}
    if "version" not in cols:
        cur.execute("ALTER TABLE documents ADD COLUMN version INTEGER DEFAULT 1")
    if "tags_json" not in cols:
        cur.execute("ALTER TABLE documents ADD COLUMN tags_json TEXT DEFAULT '[]'")


def _m0004_agent_runs_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS agent_runs (
            id TEXT PRIMARY KEY,
            agent_id TEXT NOT NULL,
            user_id TEXT,
            task_input TEXT,
            status TEXT NOT NULL,
            latency_ms INTEGER DEFAULT 0,
            output_text TEXT,
            steps_json TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_agent_runs_agent ON agent_runs(agent_id)")


def _m0006_prompt_versions_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS prompt_versions (
            id TEXT PRIMARY KEY,
            prompt_id TEXT NOT NULL,
            version_num INTEGER NOT NULL,
            template TEXT NOT NULL,
            variables_json TEXT,
            author_name TEXT,
            commit_note TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_prompt_versions_pid ON prompt_versions(prompt_id)")


def _m0007_evaluations_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS evaluations (
            id TEXT PRIMARY KEY,
            prompt_id TEXT,
            model TEXT NOT NULL,
            test_cases_count INTEGER NOT NULL,
            passed_count INTEGER NOT NULL,
            avg_score REAL NOT NULL,
            avg_latency_ms REAL NOT NULL,
            total_tokens INTEGER NOT NULL,
            results_json TEXT NOT NULL,
            created_by TEXT,
            created_at TEXT NOT NULL
        )
        """
    )


def _m0008_chats_pinned_column(cur) -> None:
    cur.execute("PRAGMA table_info(chats)")
    cols = {row[1] for row in cur.fetchall()}
    if "pinned" not in cols:
        cur.execute("ALTER TABLE chats ADD COLUMN pinned INTEGER DEFAULT 0")


def _m0009_message_feedback_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS message_feedback (
            id TEXT PRIMARY KEY,
            message_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            rating TEXT NOT NULL,
            comment TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(message_id, user_id)
        )
        """
    )


def _m0010_webhooks_tables(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS webhooks (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            target_url TEXT NOT NULL,
            events_json TEXT NOT NULL,
            secret TEXT NOT NULL,
            active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS webhook_deliveries (
            id TEXT PRIMARY KEY,
            webhook_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            signature TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )


def _m0011_scheduled_jobs_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS scheduled_jobs (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            cron_expr TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            payload_json TEXT,
            enabled INTEGER DEFAULT 1,
            next_run_at TEXT,
            last_run_at TEXT,
            runs_count INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )


def _m0012_installed_plugins_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS installed_plugins (
            plugin_id TEXT PRIMARY KEY,
            enabled INTEGER DEFAULT 1,
            config_json TEXT,
            installed_by TEXT,
            installed_at TEXT NOT NULL
        )
        """
    )


def _m0013_users_is_active_column(cur) -> None:
    cur.execute("PRAGMA table_info(users)")
    cols = {row[1] for row in cur.fetchall()}
    if "is_active" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1")


def _m0014_task_comments_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS task_comments (
            id TEXT PRIMARY KEY,
            task_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            author_name TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_task_comments_tid ON task_comments(task_id)")


def _m0015_feature_flags_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS feature_flags (
            flag_key TEXT PRIMARY KEY,
            description TEXT,
            enabled INTEGER DEFAULT 0,
            rollout_pct INTEGER DEFAULT 100,
            allowed_roles_json TEXT,
            updated_at TEXT NOT NULL
        )
        """
    )


def _m0016_workspace_settings_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS workspace_settings (
            workspace_id TEXT PRIMARY KEY,
            settings_json TEXT NOT NULL,
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
        """
    )


def _m0017_experiments_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS experiments (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            variant_a TEXT NOT NULL,
            variant_b TEXT NOT NULL,
            split_pct INTEGER DEFAULT 50,
            impressions_a INTEGER DEFAULT 0,
            impressions_b INTEGER DEFAULT 0,
            wins_a INTEGER DEFAULT 0,
            wins_b INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Running',
            created_at TEXT NOT NULL
        )
        """
    )


def _m0005_workflows_tables(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS workflows (
            id TEXT PRIMARY KEY,
            workspace_id TEXT,
            user_id TEXT,
            name TEXT NOT NULL,
            description TEXT,
            nodes_json TEXT NOT NULL,
            status TEXT DEFAULT 'Active',
            runs_count INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS workflow_runs (
            id TEXT PRIMARY KEY,
            workflow_id TEXT NOT NULL,
            user_id TEXT,
            input_text TEXT,
            status TEXT NOT NULL,
            results_json TEXT,
            latency_ms INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )


def _m0018_contact_inquiries_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contact_inquiries (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            company TEXT,
            topic TEXT DEFAULT 'General',
            message TEXT NOT NULL,
            status TEXT DEFAULT 'New',
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_contact_status ON contact_inquiries(status)")


MIGRATIONS: List[MigrationStep] = [
    ("0001_core_indexes", "Create relational lookup indexes on users, tasks, messages, notifications, and sessions", _m0001_core_indexes),
    ("0002_document_chunks_table", "Create document_chunks table for RAG vector storage", _m0002_document_chunks_table),
    ("0003_document_tags_and_version", "Add version and tags_json columns to documents", _m0003_document_tags_and_version),
    ("0004_agent_runs_table", "Create agent_runs execution history table", _m0004_agent_runs_table),
    ("0005_workflows_tables", "Create workflows and workflow_runs orchestration tables", _m0005_workflows_tables),
    ("0006_prompt_versions_table", "Create prompt_versions history table", _m0006_prompt_versions_table),
    ("0007_evaluations_table", "Create evaluations benchmark matrix table", _m0007_evaluations_table),
    ("0008_chats_pinned_column", "Add pinned column to chats table", _m0008_chats_pinned_column),
    ("0009_message_feedback_table", "Create message_feedback table for AI response ratings", _m0009_message_feedback_table),
    ("0010_webhooks_tables", "Create webhooks and webhook_deliveries tables", _m0010_webhooks_tables),
    ("0011_scheduled_jobs_table", "Create scheduled_jobs cron queue table", _m0011_scheduled_jobs_table),
    ("0012_installed_plugins_table", "Create installed_plugins marketplace state table", _m0012_installed_plugins_table),
    ("0013_users_is_active_column", "Add is_active status column to users table", _m0013_users_is_active_column),
    ("0014_task_comments_table", "Create task_comments table for task collaboration", _m0014_task_comments_table),
    ("0015_feature_flags_table", "Create feature_flags rollout configuration table", _m0015_feature_flags_table),
    ("0016_workspace_settings_table", "Create workspace_settings persistence table", _m0016_workspace_settings_table),
    ("0017_experiments_table", "Create experiments A/B tracking table", _m0017_experiments_table),
    ("0018_contact_inquiries_table", "Create contact_inquiries lead capture table", _m0018_contact_inquiries_table),
]


def run_migrations(conn=None) -> List[str]:
    """Apply all pending SQLite schema migrations idempotently and return applied versions."""
    owns_conn = conn is None
    if owns_conn:
        conn = get_db()
    cur = conn.cursor()
    _ensure_migrations_table(cur)
    cur.execute("SELECT version FROM schema_migrations")
    applied = {row[0] for row in cur.fetchall()}

    newly_applied: List[str] = []
    for version, description, fn in MIGRATIONS:
        if version in applied:
            continue
        fn(cur)
        cur.execute(
            "INSERT INTO schema_migrations (version, description, applied_at) VALUES (?, ?, ?)",
            (version, description, datetime.now(timezone.utc).isoformat()),
        )
        newly_applied.append(version)

    conn.commit()
    if owns_conn:
        conn.close()
    return newly_applied


def get_migration_status() -> Dict[str, object]:
    """Return applied and pending migration records."""
    conn = get_db()
    cur = conn.cursor()
    _ensure_migrations_table(cur)
    cur.execute("SELECT version, description, applied_at FROM schema_migrations ORDER BY version ASC")
    applied_rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    applied_versions = {r["version"] for r in applied_rows}
    pending = [{"version": v, "description": d} for v, d, _ in MIGRATIONS if v not in applied_versions]
    return {
        "applied_count": len(applied_rows),
        "pending_count": len(pending),
        "applied": applied_rows,
        "pending": pending,
    }
