"""NexaAI Enterprise Platform Management CLI."""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Optional

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


def cmd_health() -> int:
    from diagnostics import get_system_diagnostics

    diag = get_system_diagnostics()
    print(json.dumps(diag, indent=2))
    return 0


def cmd_migrate() -> int:
    from db import init_db
    from migrations import get_migration_status, run_migrations

    init_db()
    newly = run_migrations()
    status = get_migration_status()
    print(json.dumps({"newly_applied": newly, "status": status}, indent=2))
    return 0


def cmd_backup(output_path: Optional[str] = None) -> int:
    from db import init_db
    from services.backup_service import create_workspace_snapshot

    init_db()
    snap = create_workspace_snapshot()
    rendered = json.dumps(snap, indent=2)
    if output_path:
        with open(output_path, "w", encoding="utf-8") as fh:
            fh.write(rendered)
        print(f"Snapshot written to {output_path} (sha256={snap['checksum_sha256'][:16]}...)")
    else:
        print(rendered)
    return 0


def cmd_routes() -> int:
    from app import app

    rules = sorted(
        (rule.rule, sorted(rule.methods - {"HEAD", "OPTIONS"}))
        for rule in app.url_map.iter_rules()
        if rule.endpoint != "static"
    )
    for path, methods in rules:
        print(f"{','.join(methods):12s} {path}")
    print(f"Total routes: {len(rules)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexa-cli", description="NexaAI Platform Administration CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("health", help="Print runtime diagnostics and database telemetry")
    sub.add_parser("migrate", help="Initialize database and apply pending migrations")
    backup_p = sub.add_parser("backup", help="Create SHA-256 verified JSON workspace snapshot")
    backup_p.add_argument("--out", help="Write snapshot JSON to file", default=None)
    sub.add_parser("routes", help="List all registered REST API routes")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "health":
        return cmd_health()
    if args.command == "migrate":
        return cmd_migrate()
    if args.command == "backup":
        return cmd_backup(output_path=args.out)
    if args.command == "routes":
        return cmd_routes()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
