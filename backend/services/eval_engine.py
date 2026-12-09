"""Automated prompt evaluation and benchmark scoring matrix service."""
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from db import get_db
from services.chunker import estimate_tokens
from services.embedder import cosine_similarity, embed_text
from services.prompt_engine import render_prompt_template
from services.rag_chat import build_rag_grounded_reply


def score_candidate_output(output_text: str, expected_keywords: Optional[List[str]] = None, expected_text: str = "") -> float:
    """Compute composite [0.0, 1.0] quality score from keyword hits and semantic similarity."""
    out_lower = (output_text or "").lower()
    keywords = [str(k).strip().lower() for k in (expected_keywords or []) if str(k).strip()]
    kw_score = (sum(1 for k in keywords if k in out_lower) / len(keywords)) if keywords else 1.0

    if expected_text:
        sem_score = max(0.0, cosine_similarity(embed_text(output_text), embed_text(expected_text)))
        return round(0.6 * kw_score + 0.4 * sem_score, 4)
    return round(kw_score, 4)


def run_evaluation_suite(
    cases: List[Dict[str, Any]],
    model: str = "Nexa Reasoner Pro",
    prompt_id: Optional[str] = None,
    template: Optional[str] = None,
    user_id: str = "u_engineer",
    pass_threshold: float = 0.6,
) -> Dict[str, Any]:
    """Run evaluation cases against a saved or ad-hoc prompt template and persist benchmark scorecard."""
    if not isinstance(cases, list) or not cases:
        raise ValueError("At least one evaluation test case is required")

    resolved_template = template or ""
    if prompt_id and not resolved_template:
        conn = get_db()
        row = conn.execute("SELECT template FROM prompts WHERE id = ?", (prompt_id,)).fetchone()
        conn.close()
        if not row:
            raise LookupError(f"Prompt '{prompt_id}' not found")
        resolved_template = row["template"]

    if not resolved_template:
        resolved_template = "{{query}}"

    case_results: List[Dict[str, Any]] = []
    passed_count = 0
    total_tokens = 0
    total_latency = 0.0

    for idx, case in enumerate(cases):
        t0 = time.perf_counter()
        variables = case.get("variables") or {"query": case.get("input", "")}
        rendered = render_prompt_template(resolved_template, values=variables, strict=False)["rendered"]
        rag_resp = build_rag_grounded_reply(rendered, model=model, top_k=2)
        combined_text = f"{rendered}\n{rag_resp['reply']}"
        score = score_candidate_output(
            combined_text,
            expected_keywords=case.get("expected_keywords"),
            expected_text=str(case.get("expected_text", "")),
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        tokens = estimate_tokens(rendered) + estimate_tokens(rag_resp["reply"])
        passed = score >= pass_threshold
        if passed:
            passed_count += 1
        total_tokens += tokens
        total_latency += latency_ms
        case_results.append({
            "case_index": idx,
            "score": score,
            "passed": passed,
            "latency_ms": latency_ms,
            "tokens": tokens,
            "grounded": rag_resp["grounded"],
        })

    avg_score = round(sum(r["score"] for r in case_results) / len(case_results), 4)
    avg_latency = round(total_latency / len(case_results), 2)
    eval_id = f"eval_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    conn.execute(
        """
        INSERT INTO evaluations (id, prompt_id, model, test_cases_count, passed_count, avg_score, avg_latency_ms, total_tokens, results_json, created_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (eval_id, prompt_id, model, len(case_results), passed_count, avg_score, avg_latency, total_tokens, json.dumps(case_results), user_id, now),
    )
    conn.commit()
    conn.close()

    return {
        "id": eval_id,
        "prompt_id": prompt_id,
        "model": model,
        "test_cases_count": len(case_results),
        "passed_count": passed_count,
        "pass_rate": round(passed_count / len(case_results), 4),
        "avg_score": avg_score,
        "avg_latency_ms": avg_latency,
        "total_tokens": total_tokens,
        "results": case_results,
        "created_at": now,
    }


def list_evaluations(limit: int = 20) -> List[Dict[str, Any]]:
    conn = get_db()
    rows = conn.execute("SELECT * FROM evaluations ORDER BY created_at DESC LIMIT ?", (max(1, min(100, int(limit))),)).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["results"] = json.loads(d.pop("results_json", None) or "[]")
        out.append(d)
    return out
