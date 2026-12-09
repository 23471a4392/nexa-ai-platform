"""Sandboxed agent tool registry and deterministic execution runtime."""
import ast
import json
import operator
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List

from services.chunker import estimate_tokens
from services.retriever import hybrid_search

SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_ast(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPS:
        left = _safe_eval_ast(node.left)
        right = _safe_eval_ast(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("Exponent exceeds safe limit")
        return SAFE_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_OPS:
        return SAFE_OPS[type(node.op)](_safe_eval_ast(node.operand))
    raise ValueError("Unsupported or unsafe expression syntax")


def _tool_calculator(args: Dict[str, Any]) -> Dict[str, Any]:
    expr = str(args.get("expression", "")).strip()
    if not expr or len(expr) > 120:
        raise ValueError("Expression must be 1-120 characters")
    try:
        parsed = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Invalid arithmetic expression: {exc.msg}") from exc
    value = _safe_eval_ast(parsed.body)
    return {"expression": expr, "result": value}


def _tool_doc_search(args: Dict[str, Any]) -> Dict[str, Any]:
    query = str(args.get("query", "")).strip()
    top_k = int(args.get("top_k", 3))
    hits = hybrid_search(query, top_k=top_k)
    return {"query": query, "count": len(hits), "hits": hits}


def _tool_json_validator(args: Dict[str, Any]) -> Dict[str, Any]:
    raw = str(args.get("payload", "")).strip()
    parsed = json.loads(raw)
    return {
        "valid": True,
        "type": type(parsed).__name__,
        "keys": list(parsed.keys()) if isinstance(parsed, dict) else None,
    }


def _tool_time_utc(args: Dict[str, Any]) -> Dict[str, Any]:
    return {"utc_iso": datetime.now(timezone.utc).isoformat()}


def _tool_text_stats(args: Dict[str, Any]) -> Dict[str, Any]:
    text = str(args.get("text", ""))
    return {
        "characters": len(text),
        "words": len(text.split()),
        "estimated_tokens": estimate_tokens(text),
    }


TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {
    "Document Retrieval": {
        "id": "doc_search",
        "description": "Hybrid BM25 + vector search over indexed workspace knowledge",
        "handler": _tool_doc_search,
        "aliases": ["doc_search", "Vector Store"],
    },
    "Safe Calculator": {
        "id": "calculator",
        "description": "AST-validated arithmetic evaluator",
        "handler": _tool_calculator,
        "aliases": ["calculator", "Code Sandbox"],
    },
    "JSON Validator": {
        "id": "json_validator",
        "description": "Validate and inspect JSON payloads",
        "handler": _tool_json_validator,
        "aliases": ["json_validator", "Syntax Parser"],
    },
    "UTC Clock": {
        "id": "time_utc",
        "description": "Return current authoritative UTC timestamp",
        "handler": _tool_time_utc,
        "aliases": ["time_utc"],
    },
    "Text Analyzer": {
        "id": "text_stats",
        "description": "Calculate word, character, and token counts",
        "handler": _tool_text_stats,
        "aliases": ["text_stats"],
    },
}


def list_available_tools() -> List[Dict[str, Any]]:
    """Return serializable metadata for all registered agent tools."""
    return [
        {
            "name": name,
            "id": spec["id"],
            "description": spec["description"],
            "aliases": spec["aliases"],
        }
        for name, spec in TOOL_REGISTRY.items()
    ]


def _resolve_handler(tool_name: str) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    needle = (tool_name or "").strip().lower()
    for name, spec in TOOL_REGISTRY.items():
        if name.lower() == needle or spec["id"].lower() == needle:
            return spec["handler"]
        if any(a.lower() == needle for a in spec["aliases"]):
            return spec["handler"]
    raise KeyError(f"Unknown tool '{tool_name}'")


def execute_tool(tool_name: str, args: Dict[str, Any] = None) -> Dict[str, Any]:
    """Execute a registered tool safely and return output plus execution latency."""
    start = time.perf_counter()
    handler = _resolve_handler(tool_name)
    output = handler(args or {})
    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    return {
        "tool": tool_name,
        "status": "ok",
        "latency_ms": elapsed_ms,
        "output": output,
    }
