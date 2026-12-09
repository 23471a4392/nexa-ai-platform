"""Multi-step DAG workflow engine with topological validation and execution."""
import json
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from services.agent_runner import execute_agent_task
from services.guardrail_engine import evaluate_guardrails
from services.tool_runtime import execute_tool
from utils.validators import sanitize_text


def validate_dag(nodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Validate DAG nodes and dependencies using Kahn's algorithm; return nodes in topological order."""
    if not isinstance(nodes, list) or not nodes:
        raise ValueError("Workflow must contain at least one step node")

    node_map: Dict[str, Dict[str, Any]] = {}
    for idx, node in enumerate(nodes):
        if not isinstance(node, dict):
            raise ValueError(f"Node at index {idx} must be an object")
        nid = str(node.get("id", "")).strip()
        if not nid:
            raise ValueError(f"Node at index {idx} is missing required 'id'")
        if nid in node_map:
            raise ValueError(f"Duplicate workflow node id '{nid}'")
        node_map[nid] = node

    indegree: Dict[str, int] = {nid: 0 for nid in node_map}
    adj: Dict[str, List[str]] = defaultdict(list)

    for nid, node in node_map.items():
        deps = node.get("depends_on") or []
        if not isinstance(deps, list):
            raise ValueError(f"Node '{nid}' depends_on must be a list")
        for dep in deps:
            if dep not in node_map:
                raise ValueError(f"Node '{nid}' references unknown dependency '{dep}'")
            if dep == nid:
                raise ValueError(f"Node '{nid}' cannot depend on itself")
            adj[dep].append(nid)
            indegree[nid] += 1

    q = deque([nid for nid, deg in indegree.items() if deg == 0])
    ordered: List[Dict[str, Any]] = []
    while q:
        curr = q.popleft()
        ordered.append(node_map[curr])
        for nxt in adj[curr]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                q.append(nxt)

    if len(ordered) != len(node_map):
        raise ValueError("Cycle detected in workflow DAG dependencies")
    return ordered


def create_workflow(name: str, description: str, nodes: List[Dict[str, Any]], user_id: str) -> Dict[str, Any]:
    """Validate DAG and persist a workflow definition."""
    ordered = validate_dag(nodes)
    wf_id = f"wf_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()
    clean_name = sanitize_text(name, max_length=120) or "Untitled Workflow"
    clean_desc = sanitize_text(description, max_length=500)

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO workflows (id, workspace_id, user_id, name, description, nodes_json, status, runs_count, created_at)
        VALUES (?, 'ws_enterprise_1', ?, ?, ?, ?, 'Active', 0, ?)
        """,
        (wf_id, user_id, clean_name, clean_desc, json.dumps(ordered), now),
    )
    conn.commit()
    conn.close()
    return {
        "id": wf_id,
        "name": clean_name,
        "description": clean_desc,
        "nodes": ordered,
        "status": "Active",
        "runs_count": 0,
        "created_at": now,
    }


def list_workflows() -> List[Dict[str, Any]]:
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM workflows ORDER BY created_at DESC")
    rows = []
    for r in cur.fetchall():
        d = dict(r)
        d["nodes"] = json.loads(d.pop("nodes_json", None) or "[]")
        rows.append(d)
    conn.close()
    return rows


def get_workflow(workflow_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM workflows WHERE id = ?", (workflow_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["nodes"] = json.loads(d.pop("nodes_json", None) or "[]")
    return d


def execute_workflow(workflow_id: str, input_text: str, user_id: str, user_name: str = "Engineer") -> Optional[Dict[str, Any]]:
    """Execute workflow DAG nodes in topological order and persist run trace."""
    wf = get_workflow(workflow_id)
    if not wf:
        return None

    ordered_nodes = validate_dag(wf["nodes"])
    start = time.perf_counter()
    step_results: Dict[str, Any] = {}
    trace: List[Dict[str, Any]] = []

    for node in ordered_nodes:
        nid = node["id"]
        kind = node.get("type", "tool")
        upstream = {dep: step_results.get(dep) for dep in (node.get("depends_on") or [])}
        context_text = input_text
        if upstream:
            context_text = f"{input_text} | upstream={json.dumps(upstream)[:300]}"

        if kind == "guardrail":
            out = evaluate_guardrails(input_text)
        elif kind == "agent":
            agent_id = node.get("agent_id", "agent_1")
            out = execute_agent_task(agent_id, user_id, user_name, context_text)
        else:
            tool_name = node.get("tool", "text_stats")
            args = dict(node.get("args") or {})
            if tool_name in ("doc_search", "Document Retrieval") and "query" not in args:
                args["query"] = input_text
            elif tool_name in ("text_stats", "Text Analyzer") and "text" not in args:
                args["text"] = context_text
            out = execute_tool(tool_name, args)

        step_results[nid] = out
        trace.append({"node_id": nid, "type": kind, "status": "completed", "output": out})

    elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))
    run_id = f"wfrun_{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO workflow_runs (id, workflow_id, user_id, input_text, status, results_json, latency_ms, created_at)
        VALUES (?, ?, ?, ?, 'completed', ?, ?, ?)
        """,
        (run_id, workflow_id, user_id, input_text, json.dumps(trace), elapsed_ms, now),
    )
    cur.execute("UPDATE workflows SET runs_count = runs_count + 1 WHERE id = ?", (workflow_id,))
    conn.commit()
    conn.close()

    return {
        "run_id": run_id,
        "workflow_id": workflow_id,
        "workflow_name": wf["name"],
        "status": "completed",
        "latency_ms": elapsed_ms,
        "steps": trace,
        "created_at": now,
    }


def list_workflow_runs(workflow_id: str) -> Optional[List[Dict[str, Any]]]:
    if not get_workflow(workflow_id):
        return None
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM workflow_runs WHERE workflow_id = ? ORDER BY created_at DESC LIMIT 25", (workflow_id,))
    runs = []
    for r in cur.fetchall():
        d = dict(r)
        d["steps"] = json.loads(d.pop("results_json", None) or "[]")
        runs.append(d)
    conn.close()
    return runs
