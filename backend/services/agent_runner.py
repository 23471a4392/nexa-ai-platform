"""Persistent autonomous agent execution runtime with step-by-step tool trace logging."""
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from services.guardrail_engine import evaluate_guardrails
from services.tool_runtime import execute_tool


def execute_agent_task(agent_id: str, user_id: str, user_name: str, task_input: str) -> Dict[str, Any]:
    """Execute an agent task through guardrails + configured tools and persist run history."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM agents WHERE id = ?", (agent_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return {"not_found": True}

    agent = dict(row)
    conn.close()

    if agent.get("status") == "Paused":
        return {"paused": True, "agent": agent["name"]}

    start = time.perf_counter()
    steps: List[Dict[str, Any]] = []

    guard = evaluate_guardrails(task_input)
    steps.append({"step": "guardrail_check", "status": "passed" if guard["allowed"] else "blocked", "detail": guard})
    if not guard["allowed"]:
        return {"blocked": True, "guardrail": guard}

    tools = json.loads(agent.get("tools_json") or "[]")
    tool_outputs: List[Dict[str, Any]] = []
    for tool_name in tools[:3]:
        try:
            lower_tool = tool_name.lower()
            if "retrieval" in lower_tool or "vector" in lower_tool or "search" in lower_tool:
                args = {"query": task_input, "top_k": 2}
            elif "calculator" in lower_tool:
                args = {"expression": task_input}
            elif "json" in lower_tool:
                args = {"payload": task_input}
            else:
                args = {"text": task_input}
            res = execute_tool(tool_name, args)
            tool_outputs.append(res)
            steps.append({"step": f"tool:{tool_name}", "status": "ok", "latency_ms": res["latency_ms"], "output": res["output"]})
        except (KeyError, ValueError, SyntaxError, ZeroDivisionError, json.JSONDecodeError) as exc:
            steps.append({"step": f"tool:{tool_name}", "status": "skipped", "reason": str(exc)})

    elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))
    now = datetime.now(timezone.utc).isoformat()
    run_id = f"run_{uuid.uuid4().hex[:10]}"

    result_text = (
        f"Agent '{agent['name']}' ({agent['model']}) completed task '{task_input}' "
        f"using {len(tool_outputs)} verified tool invocation(s) in {elapsed_ms}ms."
    )

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO agent_runs (id, agent_id, user_id, task_input, status, latency_ms, output_text, steps_json, created_at)
        VALUES (?, ?, ?, ?, 'completed', ?, ?, ?, ?)
        """,
        (run_id, agent_id, user_id, task_input, elapsed_ms, result_text, json.dumps(steps), now),
    )
    cur.execute(
        "UPDATE agents SET executions_count = executions_count + 1, last_run = ? WHERE id = ?",
        (now, agent_id),
    )
    conn.commit()
    conn.close()

    return {
        "run_id": run_id,
        "status": "completed",
        "agent": agent["name"],
        "task": task_input,
        "latency_ms": elapsed_ms,
        "result": result_text,
        "steps": steps,
        "created_at": now,
    }


def list_agent_runs(agent_id: str, limit: int = 20) -> Optional[List[Dict[str, Any]]]:
    """Return execution history rows for an agent, or None if agent does not exist."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM agents WHERE id = ?", (agent_id,))
    if not cur.fetchone():
        conn.close()
        return None
    cur.execute(
        "SELECT * FROM agent_runs WHERE agent_id = ? ORDER BY created_at DESC LIMIT ?",
        (agent_id, max(1, min(100, int(limit)))),
    )
    runs = []
    for r in cur.fetchall():
        d = dict(r)
        d["steps"] = json.loads(d.pop("steps_json", None) or "[]")
        runs.append(d)
    conn.close()
    return runs
