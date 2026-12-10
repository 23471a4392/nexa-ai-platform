"""Structured inference completion router with model validation, guardrails, and token accounting."""
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from db import get_db
from middleware.errors import APIError
from services.chunker import estimate_tokens
from services.guardrail_engine import evaluate_guardrails
from services.model_registry import estimate_inference_cost, get_model
from services.rag_chat import build_rag_grounded_reply


def run_completion(
    prompt: str,
    model_name: str = "Nexa Reasoner Pro",
    use_rag: bool = True,
    max_tokens: int = 1024,
    temperature: float = 0.3,
) -> Dict[str, Any]:
    """Route a completion request through guardrails, model validation, RAG grounding, and cost accounting."""
    cleaned = (prompt or "").strip()
    if not cleaned:
        raise APIError("Prompt is required", status_code=400, code="missing_prompt")

    model = get_model(model_name)
    if not model:
        raise APIError(f"Unknown model '{model_name}'", status_code=404, code="model_not_found")

    if max_tokens < 1 or max_tokens > model["context_window"]:
        raise APIError(
            f"max_tokens must be between 1 and {model['context_window']}",
            status_code=422,
            code="invalid_max_tokens",
        )

    guardrail = evaluate_guardrails(cleaned)
    if not guardrail["allowed"]:
        raise APIError(
            "Inference prompt blocked by security guardrails",
            status_code=400,
            code="guardrail_blocked",
            details=guardrail,
        )

    t0 = time.perf_counter()
    if use_rag:
        rag = build_rag_grounded_reply(cleaned, model=model["name"], top_k=3)
        output_text = rag["reply"]
        citations = rag["citations"]
        grounded = rag["grounded"]
    else:
        output_text = (
            f"[{model['name']}] Processed completion cleanly at temperature={temperature}. "
            f"Input summary: {cleaned[:160]}"
        )
        citations = []
        grounded = False

    in_tokens = estimate_tokens(cleaned)
    out_tokens = min(max_tokens, estimate_tokens(output_text))
    total_tokens = in_tokens + out_tokens
    cost_info = estimate_inference_cost(model["id"], in_tokens, out_tokens)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    conn = get_db()
    conn.execute(
        "UPDATE workspaces SET tokens_used = tokens_used + ?, requests_count = requests_count + 1 WHERE id = 'ws_enterprise_1'",
        (total_tokens,),
    )
    conn.commit()
    conn.close()

    return {
        "id": f"cmpl_{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model": model["name"],
        "model_id": model["id"],
        "output": output_text,
        "grounded": grounded,
        "citations": citations,
        "latency_ms": latency_ms,
        "usage": {
            "prompt_tokens": in_tokens,
            "completion_tokens": out_tokens,
            "total_tokens": total_tokens,
            "cost_usd": cost_info["total_cost_usd"],
        },
    }
