"""Autonomous agents, tool execution runtime, and multi-step DAG workflow routes."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request

from core_helpers import create_notification, get_current_user, log_audit
from db import get_db
from services.agent_manager import clone_agent, get_agent_by_id, update_agent_config
from services.agent_runner import execute_agent_task, list_agent_runs
from services.tool_runtime import execute_tool, list_available_tools
from services.workflow_engine import (
    create_workflow,
    execute_workflow,
    get_workflow,
    list_workflow_runs,
    list_workflows,
)
from utils.validators import sanitize_text

agents_workflows_bp = Blueprint("agents_workflows_bp", __name__)


@agents_workflows_bp.get('/api/workflows')
def list_workflows_endpoint():
    return jsonify(list_workflows())


@agents_workflows_bp.post('/api/workflows')
def create_workflow_endpoint():
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    try:
        wf = create_workflow(
            name=data.get('name', 'Untitled Workflow'),
            description=data.get('description', ''),
            nodes=data.get('nodes', []),
            user_id=user['id'],
        )
        return jsonify({"status": "success", "workflow": wf}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422


@agents_workflows_bp.get('/api/workflows/<workflow_id>')
def get_workflow_endpoint(workflow_id):
    wf = get_workflow(workflow_id)
    if not wf:
        return jsonify({"error": "Workflow not found"}), 404
    return jsonify(wf)


@agents_workflows_bp.post('/api/workflows/<workflow_id>/run')
def run_workflow_endpoint(workflow_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    input_text = sanitize_text(data.get('input', 'Analyze workspace compliance'), max_length=1000) or 'Analyze workspace compliance'
    result = execute_workflow(workflow_id, input_text, user['id'], user.get('name', 'Engineer'))
    if not result:
        return jsonify({"error": "Workflow not found"}), 404
    return jsonify(result)


@agents_workflows_bp.get('/api/workflows/<workflow_id>/runs')
def list_workflow_runs_endpoint(workflow_id):
    runs = list_workflow_runs(workflow_id)
    if runs is None:
        return jsonify({"error": "Workflow not found"}), 404
    return jsonify({"workflow_id": workflow_id, "count": len(runs), "runs": runs})


@agents_workflows_bp.get('/api/tools')
def get_tools_endpoint():
    """List all registered autonomous agent tools and aliases."""
    return jsonify({"tools": list_available_tools()})


@agents_workflows_bp.post('/api/tools/execute')
def execute_tool_endpoint():
    """Execute a sandboxed agent tool by name or alias."""
    data = request.get_json(silent=True) or {}
    tool_name = str(data.get('tool', '')).strip()
    args = data.get('args') or {}
    if not tool_name:
        return jsonify({"error": "Tool name is required"}), 400
    try:
        result = execute_tool(tool_name, args)
        return jsonify(result)
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, json.JSONDecodeError, ZeroDivisionError) as exc:
        return jsonify({"error": f"Tool execution error: {exc}"}), 422


@agents_workflows_bp.get('/api/agents')
def list_agents():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM agents ORDER BY created_at DESC')
    agents = []
    for r in cur.fetchall():
        d = dict(r)
        d['tools'] = json.loads(d.get('tools_json') or '[]')
        agents.append(d)
    conn.close()
    return jsonify(agents)


@agents_workflows_bp.post('/api/agents')
def create_agent():
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip() or 'Untitled Agent'
    role = data.get('role', 'Operations').strip()
    model = data.get('model', 'Nexa Reasoner Pro').strip()
    prompt = data.get('system_prompt', 'Execute automated workflows.').strip()
    tools = data.get('tools', ['Document Retrieval'])

    agent_id = f"agent_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO agents (id, workspace_id, user_id, name, role, model, status, executions_count, schedule, system_prompt, tools_json, last_run, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''',
        (agent_id, 'ws_enterprise_1', user['id'], name, role, model, 'Active', 0, 'On-Demand', prompt, json.dumps(tools), 'Just now', now),
    )

    log_audit(conn, user['id'], user['name'], 'AGENT_DEPLOY', f"Deployed agent {name} ({model})")
    create_notification(conn, 'all', user['id'], 'New Agent Deployed', f"{name} is active with {len(tools)} tools.", 'info')
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "id": agent_id, "name": name}), 201


@agents_workflows_bp.get('/api/agents/<agent_id>')
def get_agent_detail_endpoint(agent_id):
    agent = get_agent_by_id(agent_id)
    if not agent:
        return jsonify({"error": "Agent not found"}), 404
    return jsonify(agent)


@agents_workflows_bp.route('/api/agents/<agent_id>', methods=['PUT', 'PATCH'])
def update_agent_endpoint(agent_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    updated = update_agent_config(agent_id, data)
    if not updated:
        return jsonify({"error": "Agent not found"}), 404
    conn = get_db()
    log_audit(conn, user['id'], user.get('name', 'Engineer'), 'AGENT_UPDATE', f"Updated agent {updated['name']}")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "agent": updated})


@agents_workflows_bp.post('/api/agents/<agent_id>/clone')
def clone_agent_endpoint(agent_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    cloned = clone_agent(agent_id, user['id'], new_name=data.get('name'))
    if not cloned:
        return jsonify({"error": "Agent not found"}), 404
    conn = get_db()
    log_audit(conn, user['id'], user.get('name', 'Engineer'), 'AGENT_CLONE', f"Cloned agent {agent_id} as {cloned['name']}")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "agent": cloned}), 201


@agents_workflows_bp.post('/api/agents/<agent_id>/toggle')
def toggle_agent(agent_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT status, name FROM agents WHERE id = ?', (agent_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Agent not found"}), 404

    new_status = 'Paused' if row['status'] == 'Active' else 'Active'
    cur.execute('UPDATE agents SET status = ? WHERE id = ?', (new_status, agent_id))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "agent_status": new_status})


@agents_workflows_bp.post('/api/agents/<agent_id>/run')
def run_agent(agent_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    data = request.get_json(silent=True) or {}
    task_input = sanitize_text(data.get('task', 'Default execution task'), max_length=1000) or 'Default execution task'

    outcome = execute_agent_task(agent_id, user['id'], user.get('name', 'Engineer'), task_input)
    if outcome.get("not_found"):
        return jsonify({"error": "Agent not found"}), 404
    if outcome.get("paused"):
        return jsonify({"error": f"Agent '{outcome['agent']}' is paused and cannot run"}), 409
    if outcome.get("blocked"):
        return jsonify({"error": "Agent task blocked by guardrails", "guardrail": outcome["guardrail"]}), 400

    conn = get_db()
    log_audit(conn, user['id'], user.get('name', 'Engineer'), 'AGENT_EXECUTE', f"Executed agent {outcome['agent']}: {task_input}")
    conn.commit()
    conn.close()

    return jsonify(outcome)


@agents_workflows_bp.get('/api/agents/<agent_id>/runs')
def get_agent_runs_endpoint(agent_id):
    limit = int(request.args.get('limit', 20))
    runs = list_agent_runs(agent_id, limit=limit)
    if runs is None:
        return jsonify({"error": "Agent not found"}), 404
    return jsonify({"agent_id": agent_id, "count": len(runs), "runs": runs})


@agents_workflows_bp.delete('/api/agents/<agent_id>')
def delete_agent(agent_id):
    user = get_current_user() or {'id': 'u_engineer', 'name': 'Sarah Chen'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM agents WHERE id = ?', (agent_id,))
    log_audit(conn, user['id'], user['name'], 'AGENT_DELETE', f"Decommissioned agent {agent_id}")
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": agent_id})
