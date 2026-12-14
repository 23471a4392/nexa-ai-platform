"""Unified cross-entity spotlight search across workspace resources."""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

from db import get_db
from middleware.errors import APIError

# Mapping of entity type -> (table, id_col, title_col, secondary_col, text_col, tab_target)
SEARCH_SPECS: Dict[str, Tuple[str, str, str, str, str, str]] = {
    "documents": ("documents", "id", "name", "doc_type", "content", "documents"),
    "agents": ("agents", "id", "name", "role", "system_prompt", "agents"),
    "prompts": ("prompts", "id", "title", "category", "template", "prompts"),
    "chats": ("chats", "id", "title", "model", "title", "chat"),
    "tasks": ("tasks", "id", "title", "status", "description", "tasks"),
}


def _score_match(query_lower: str, title: str, secondary: str, body: str) -> float:
    t = (title or "").lower()
    s = (secondary or "").lower()
    b = (body or "").lower()
    if t == query_lower:
        return 100.0
    if t.startswith(query_lower):
        return 85.0
    if query_lower in t:
        return 70.0
    if query_lower in s:
        return 50.0
    if query_lower in b:
        return 30.0
    return 0.0


def unified_search(
    query: str,
    types: Optional[Iterable[str]] = None,
    limit: int = 20,
) -> Dict[str, object]:
    """Search across documents, agents, prompts, chats, and tasks with relevance scoring."""
    clean_q = (query or "").strip()
    if len(clean_q) < 1:
        raise APIError("Search query parameter 'q' is required", status_code=422, code="missing_query")

    selected_types: List[str]
    if types:
        selected_types = [t.strip().lower() for t in types if t.strip().lower() in SEARCH_SPECS]
        if not selected_types:
            raise APIError(
                f"Invalid search types. Supported: {', '.join(SEARCH_SPECS.keys())}",
                status_code=422,
                code="invalid_search_type",
            )
    else:
        selected_types = list(SEARCH_SPECS.keys())

    capped_limit = max(1, min(int(limit), 100))
    like_pattern = f"%{clean_q}%"
    query_lower = clean_q.lower()

    results: List[Dict[str, object]] = []
    counts_by_type: Dict[str, int] = {t: 0 for t in selected_types}

    conn = get_db()
    cur = conn.cursor()
    for kind in selected_types:
        table, id_col, title_col, secondary_col, text_col, tab_target = SEARCH_SPECS[kind]
        sql = (
            f"SELECT {id_col} AS id, {title_col} AS title, "
            f"{secondary_col} AS subtitle, COALESCE({text_col}, '') AS body "
            f"FROM {table} "
            f"WHERE LOWER({title_col}) LIKE LOWER(?) "
            f"OR LOWER(COALESCE({secondary_col}, '')) LIKE LOWER(?) "
            f"OR LOWER(COALESCE({text_col}, '')) LIKE LOWER(?) "
            f"LIMIT ?"
        )
        cur.execute(sql, (like_pattern, like_pattern, like_pattern, capped_limit))
        rows = cur.fetchall()
        for row in rows:
            score = _score_match(query_lower, row["title"], row["subtitle"], row["body"])
            results.append(
                {
                    "id": row["id"],
                    "kind": kind,
                    "title": row["title"],
                    "subtitle": row["subtitle"] or kind.title(),
                    "score": score,
                    "tab": tab_target,
                }
            )
            counts_by_type[kind] += 1
    conn.close()

    results.sort(key=lambda r: (-float(r["score"]), str(r["title"]).lower()))
    return {
        "query": clean_q,
        "total": len(results),
        "counts": counts_by_type,
        "results": results[:capped_limit],
    }
