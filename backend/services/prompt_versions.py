"""Prompt template versioning and unified diff comparison service."""
import difflib
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from services.prompt_engine import extract_template_variables


def record_prompt_version(
    prompt_id: str,
    template: str,
    author_name: str,
    commit_note: str = "Revision",
    update_main_prompt: bool = True,
) -> Optional[Dict[str, Any]]:
    """Save a new numbered prompt version snapshot in SQLite."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, template, author_name FROM prompts WHERE id = ?", (prompt_id,))
    prompt_row = cur.fetchone()
    if not prompt_row:
        conn.close()
        return None

    cur.execute("SELECT COALESCE(MAX(version_num), 0) FROM prompt_versions WHERE prompt_id = ?", (prompt_id,))
    max_ver = cur.fetchone()[0]

    # Seed v1 from existing prompt template if no versions recorded yet and updating
    now = datetime.now(timezone.utc).isoformat()
    if max_ver == 0 and update_main_prompt and prompt_row["template"] != template:
        v1_vars = [s["name"] for s in extract_template_variables(prompt_row["template"])]
        cur.execute(
            """
            INSERT INTO prompt_versions (id, prompt_id, version_num, template, variables_json, author_name, commit_note, created_at)
            VALUES (?, ?, 1, ?, ?, ?, 'Initial version', ?)
            """,
            (f"pver_{uuid.uuid4().hex[:8]}", prompt_id, prompt_row["template"], json.dumps(v1_vars), prompt_row["author_name"] or author_name, now),
        )
        max_ver = 1

    next_ver = max_ver + 1
    vars_list = [s["name"] for s in extract_template_variables(template)]
    ver_id = f"pver_{uuid.uuid4().hex[:8]}"
    cur.execute(
        """
        INSERT INTO prompt_versions (id, prompt_id, version_num, template, variables_json, author_name, commit_note, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (ver_id, prompt_id, next_ver, template, json.dumps(vars_list), author_name, commit_note, now),
    )

    if update_main_prompt:
        cur.execute(
            "UPDATE prompts SET template = ?, variables_json = ? WHERE id = ?",
            (template, json.dumps(vars_list), prompt_id),
        )

    conn.commit()
    conn.close()
    return {
        "id": ver_id,
        "prompt_id": prompt_id,
        "version_num": next_ver,
        "template": template,
        "variables": vars_list,
        "author_name": author_name,
        "commit_note": commit_note,
        "created_at": now,
    }


def list_prompt_versions(prompt_id: str) -> Optional[List[Dict[str, Any]]]:
    """List recorded version snapshots for a prompt ordered newest-first."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, template, author_name, created_at FROM prompts WHERE id = ?", (prompt_id,))
    prompt_row = cur.fetchone()
    if not prompt_row:
        conn.close()
        return None

    cur.execute("SELECT * FROM prompt_versions WHERE prompt_id = ? ORDER BY version_num DESC", (prompt_id,))
    rows = []
    for r in cur.fetchall():
        d = dict(r)
        d["variables"] = json.loads(d.pop("variables_json", None) or "[]")
        rows.append(d)
    conn.close()

    if not rows:
        rows.append({
            "id": f"pver_init_{prompt_id}",
            "prompt_id": prompt_id,
            "version_num": 1,
            "template": prompt_row["template"],
            "variables": [s["name"] for s in extract_template_variables(prompt_row["template"])],
            "author_name": prompt_row["author_name"],
            "commit_note": "Initial version",
            "created_at": prompt_row["created_at"],
        })
    return rows


def diff_prompt_versions(prompt_id: str, v1: int, v2: int) -> Optional[Dict[str, Any]]:
    """Compute a unified diff between two numbered prompt versions."""
    versions = list_prompt_versions(prompt_id)
    if versions is None:
        return None
    by_num = {v["version_num"]: v for v in versions}
    if v1 not in by_num or v2 not in by_num:
        raise ValueError(f"Requested version(s) v{v1}/v{v2} not found for prompt '{prompt_id}'")

    lines1 = by_num[v1]["template"].splitlines(keepends=True)
    lines2 = by_num[v2]["template"].splitlines(keepends=True)
    diff_lines = list(
        difflib.unified_diff(
            lines1,
            lines2,
            fromfile=f"{prompt_id}@v{v1}",
            tofile=f"{prompt_id}@v{v2}",
        )
    )
    return {
        "prompt_id": prompt_id,
        "from_version": v1,
        "to_version": v2,
        "diff": "".join(diff_lines),
        "changed": len(diff_lines) > 0,
    }
