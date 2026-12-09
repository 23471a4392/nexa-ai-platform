"""Prompt template variable extractor and strict renderer service."""
import re
from typing import Any, Dict, List, Optional

from db import get_db
from middleware.errors import APIError
from services.chunker import estimate_tokens

VAR_PATTERN = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)(?:\|([^}]*))?\s*\}\}")


def extract_template_variables(template: str) -> List[Dict[str, Optional[str]]]:
    """Extract ordered unique template variables and optional default values."""
    seen = set()
    specs: List[Dict[str, Optional[str]]] = []
    for match in VAR_PATTERN.finditer(template or ""):
        name = match.group(1)
        default = match.group(2)
        if name not in seen:
            seen.add(name)
            specs.append({"name": name, "default": default.strip() if default is not None else None})
    return specs


def render_prompt_template(template: str, values: Optional[Dict[str, Any]] = None, strict: bool = True) -> Dict[str, Any]:
    """Substitute {{var}} and {{var|default}} placeholders with optional strict validation."""
    provided = dict(values or {})
    specs = extract_template_variables(template)
    missing: List[str] = []
    resolved: Dict[str, str] = {}

    for spec in specs:
        name = spec["name"]
        if name in provided and provided[name] is not None and str(provided[name]) != "":
            resolved[name] = str(provided[name])
        elif spec["default"] is not None:
            resolved[name] = spec["default"]
        elif strict:
            missing.append(name)
        else:
            resolved[name] = f"{{{{{name}}}}}"

    if missing:
        raise APIError(
            f"Missing required prompt variable(s): {', '.join(missing)}",
            status_code=422,
            code="missing_template_variables",
            details={"missing": missing},
        )

    def _replace(match):
        var_name = match.group(1)
        return resolved.get(var_name, match.group(0))

    rendered = VAR_PATTERN.sub(_replace, template or "")
    return {
        "rendered": rendered,
        "variables": resolved,
        "token_estimate": estimate_tokens(rendered),
    }


def render_saved_prompt(prompt_id: str, values: Optional[Dict[str, Any]] = None, strict: bool = True) -> Optional[Dict[str, Any]]:
    """Fetch a prompt from SQLite, render it, and increment uses_count."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM prompts WHERE id = ?", (prompt_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None

    prompt = dict(row)
    result = render_prompt_template(prompt["template"], values=values, strict=strict)
    cur.execute("UPDATE prompts SET uses_count = uses_count + 1 WHERE id = ?", (prompt_id,))
    conn.commit()
    conn.close()
    return {
        "prompt_id": prompt_id,
        "title": prompt["title"],
        "category": prompt["category"],
        **result,
    }
