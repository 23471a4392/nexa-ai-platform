"""AI Model Registry with capability metadata, context limits, and token pricing."""
from typing import Any, Dict, List, Optional

MODEL_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "nexa-reasoner-pro",
        "name": "Nexa Reasoner Pro",
        "family": "reasoning",
        "context_window": 128000,
        "capabilities": ["chat", "rag", "reasoning", "tools", "json"],
        "input_cost_per_1k": 0.0030,
        "output_cost_per_1k": 0.0090,
        "avg_latency_ms": 420,
        "tier_required": "Starter",
        "status": "operational",
    },
    {
        "id": "nexa-reasoner",
        "name": "Nexa Reasoner",
        "family": "reasoning",
        "context_window": 64000,
        "capabilities": ["chat", "rag", "reasoning"],
        "input_cost_per_1k": 0.0015,
        "output_cost_per_1k": 0.0045,
        "avg_latency_ms": 280,
        "tier_required": "Starter",
        "status": "operational",
    },
    {
        "id": "nexa-flash-2",
        "name": "Nexa Flash 2.0",
        "family": "fast",
        "context_window": 32000,
        "capabilities": ["chat", "rag", "classification", "tools"],
        "input_cost_per_1k": 0.0004,
        "output_cost_per_1k": 0.0012,
        "avg_latency_ms": 95,
        "tier_required": "Starter",
        "status": "operational",
    },
    {
        "id": "nexa-code-specialist",
        "name": "Nexa Code Specialist",
        "family": "coding",
        "context_window": 64000,
        "capabilities": ["chat", "coding", "tools", "json"],
        "input_cost_per_1k": 0.0020,
        "output_cost_per_1k": 0.0060,
        "avg_latency_ms": 310,
        "tier_required": "Pro",
        "status": "operational",
    },
    {
        "id": "nexa-embed-v1",
        "name": "Nexa Embed v1",
        "family": "embeddings",
        "context_window": 8192,
        "capabilities": ["embeddings", "semantic-search"],
        "input_cost_per_1k": 0.0001,
        "output_cost_per_1k": 0.0,
        "avg_latency_ms": 22,
        "tier_required": "Starter",
        "status": "operational",
    },
]


def list_models(capability: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return all registered models, optionally filtered by capability."""
    if not capability:
        return list(MODEL_CATALOG)
    cap = capability.strip().lower()
    return [m for m in MODEL_CATALOG if cap in [c.lower() for c in m["capabilities"]]]


def get_model(identifier: str) -> Optional[Dict[str, Any]]:
    """Resolve a model by ID or display name."""
    needle = (identifier or "").strip().lower()
    for m in MODEL_CATALOG:
        if m["id"].lower() == needle or m["name"].lower() == needle:
            return m
    return None


def estimate_inference_cost(identifier: str, input_tokens: int, output_tokens: int) -> Dict[str, Any]:
    """Calculate USD inference cost for a given model and token counts."""
    model = get_model(identifier) or MODEL_CATALOG[0]
    in_tok = max(0, int(input_tokens))
    out_tok = max(0, int(output_tokens))
    in_cost = (in_tok / 1000.0) * model["input_cost_per_1k"]
    out_cost = (out_tok / 1000.0) * model["output_cost_per_1k"]
    total = round(in_cost + out_cost, 6)
    return {
        "model_id": model["id"],
        "model_name": model["name"],
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "input_cost_usd": round(in_cost, 6),
        "output_cost_usd": round(out_cost, 6),
        "total_cost_usd": total,
    }
