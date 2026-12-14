"""Prompt library, versioning, template rendering, and evaluation benchmark routes."""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request

from core_helpers import get_current_user
from db import get_db
from services.eval_engine import list_evaluations, run_evaluation_suite
from services.prompt_engine import render_prompt_template, render_saved_prompt
from services.prompt_versions import diff_prompt_versions, list_prompt_versions, record_prompt_version
from utils.validators import sanitize_text

prompts_evals_bp = Blueprint("prompts_evals_bp", __name__)


@prompts_evals_bp.get('/api/prompts')
def list_prompts():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM prompts ORDER BY created_at DESC')
    prompts = []
    for r in cur.fetchall():
        d = dict(r)
        d['variables'] = json.loads(d.get('variables_json') or '[]')
        prompts.append(d)
    conn.close()
    return jsonify(prompts)


@prompts_evals_bp.post('/api/prompts')
def create_prompt():
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    title = data.get('title', '').strip() or 'Untitled Prompt'
    category = data.get('category', 'General').strip()
    template = data.get('template', '').strip() or 'Prompt template content.'

    variables = re.findall(r'\{\{([a-zA-Z0-9_]+)\}\}', template)
    prompt_id = f"prompt_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO prompts (id, workspace_id, user_id, title, category, template, variables_json, uses_count, author_name, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
        ''',
        (prompt_id, 'ws_enterprise_1', user['id'], title, category, template, json.dumps(variables), user['name'], now),
    )
    conn.commit()
    conn.close()
    record_prompt_version(prompt_id, template, user['name'], commit_note='Initial version', update_main_prompt=False)

    return jsonify({"status": "success", "id": prompt_id, "title": title, "variables": variables}), 201


@prompts_evals_bp.put('/api/prompts/<prompt_id>')
def update_prompt_endpoint(prompt_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    template = str(data.get('template', '')).strip()
    if not template:
        return jsonify({"error": "Updated template is required"}), 400
    commit_note = sanitize_text(data.get('commit_note', 'Updated template'), max_length=200) or 'Updated template'
    ver = record_prompt_version(prompt_id, template, user.get('name', 'Engineer'), commit_note=commit_note)
    if not ver:
        return jsonify({"error": "Prompt not found"}), 404
    return jsonify({"status": "success", "version": ver})


@prompts_evals_bp.get('/api/prompts/<prompt_id>/versions')
def get_prompt_versions_endpoint(prompt_id):
    versions = list_prompt_versions(prompt_id)
    if versions is None:
        return jsonify({"error": "Prompt not found"}), 404
    return jsonify({"prompt_id": prompt_id, "count": len(versions), "versions": versions})


@prompts_evals_bp.get('/api/prompts/<prompt_id>/diff')
def diff_prompt_versions_endpoint(prompt_id):
    v1 = int(request.args.get('v1', 1))
    v2 = int(request.args.get('v2', 2))
    try:
        diff = diff_prompt_versions(prompt_id, v1, v2)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    if diff is None:
        return jsonify({"error": "Prompt not found"}), 404
    return jsonify(diff)


@prompts_evals_bp.post('/api/prompts/preview')
def preview_prompt_endpoint():
    """Render an ad-hoc prompt template with provided variables."""
    data = request.get_json(silent=True) or {}
    template = str(data.get('template', ''))
    variables = data.get('variables') or {}
    strict = bool(data.get('strict', True))
    return jsonify(render_prompt_template(template, values=variables, strict=strict))


@prompts_evals_bp.post('/api/prompts/<prompt_id>/render')
def render_prompt_endpoint(prompt_id):
    """Render a saved prompt template by ID and increment usage count."""
    data = request.get_json(silent=True) or {}
    variables = data.get('variables') or {}
    strict = bool(data.get('strict', True))
    rendered = render_saved_prompt(prompt_id, values=variables, strict=strict)
    if not rendered:
        return jsonify({"error": "Prompt not found"}), 404
    return jsonify(rendered)


@prompts_evals_bp.get('/api/evaluations')
def list_evaluations_endpoint():
    limit = int(request.args.get('limit', 20))
    return jsonify(list_evaluations(limit=limit))


@prompts_evals_bp.post('/api/evaluations')
def run_evaluation_endpoint():
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    try:
        scorecard = run_evaluation_suite(
            cases=data.get('cases', []),
            model=data.get('model', 'Nexa Reasoner Pro'),
            prompt_id=data.get('prompt_id'),
            template=data.get('template'),
            user_id=user['id'],
            pass_threshold=float(data.get('pass_threshold', 0.6)),
        )
        return jsonify({"status": "success", "evaluation": scorecard}), 201
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422


@prompts_evals_bp.delete('/api/prompts/<prompt_id>')
def delete_prompt(prompt_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM prompts WHERE id = ?', (prompt_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": prompt_id})
