"""Unified local quality gate runner: AST/bytecode checks, JS syntax, and route verification."""
from __future__ import annotations

import ast
import os
import py_compile
import subprocess
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def check_python_sources() -> int:
    checked = 0
    for folder in ("backend/blueprints", "backend/services", "backend/middleware", "backend/utils", "scripts", "tests"):
        full_dir = os.path.join(ROOT_DIR, folder)
        if not os.path.isdir(full_dir):
            continue
        for root, _, files in os.walk(full_dir):
            for fname in files:
                if not fname.endswith(".py"):
                    continue
                path = os.path.join(root, fname)
                py_compile.compile(path, doraise=True)
                with open(path, encoding="utf-8-sig") as fh:
                    ast.parse(fh.read(), filename=path)
                checked += 1
    for root_py in ("backend/app.py", "backend/db.py", "backend/migrations.py", "backend/core_helpers.py", "backend/wsgi.py"):
        path = os.path.join(ROOT_DIR, root_py)
        py_compile.compile(path, doraise=True)
        checked += 1
    print(f"[quality-gate] Python AST + bytecode verified across {checked} files.")
    return checked


def check_js_syntax() -> None:
    app_js = os.path.join(ROOT_DIR, "frontend", "app.js")
    res = subprocess.run(["node", "--check", app_js], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"node --check failed:\n{res.stderr}")
    print("[quality-gate] Frontend JavaScript syntax check passed (node --check).")


def check_flask_routes() -> None:
    cli_py = os.path.join(ROOT_DIR, "scripts", "nexa_cli.py")
    res = subprocess.run([sys.executable, cli_py, "routes"], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Route verification failed:\n{res.stderr}")
    last_line = [ln for ln in res.stdout.splitlines() if ln.strip()][-1]
    print(f"[quality-gate] Flask blueprint routing OK ({last_line}).")


def main() -> int:
    check_python_sources()
    check_js_syntax()
    check_flask_routes()
    print("[quality-gate] ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
