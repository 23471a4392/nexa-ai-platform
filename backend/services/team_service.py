"""Team member role management, deactivation, and user profile service."""
from typing import Any, Dict, Optional

from db import get_db
from middleware.errors import APIError
from services.token_service import revoke_all_user_sessions
from utils.validators import sanitize_text, validate_enum

ROLE_TITLES = {
    "admin": "Platform Administrator",
    "engineer": "AI Systems Engineer",
    "knowledge_manager": "Knowledge & RAG Specialist",
    "operator": "Operations & Support Lead",
    "member": "Enterprise Solutions Analyst",
}

SAFE_USER_COLS = "id, email, name, role, role_title, initials, avatar_photo, workspace_id, COALESCE(is_active, 1) AS is_active, created_at"


def get_safe_user(user_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db()
    row = conn.execute(f"SELECT {SAFE_USER_COLS} FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["is_active"] = bool(d.get("is_active", 1))
    return d


def update_member_role(target_user_id: str, new_role: str) -> Optional[Dict[str, Any]]:
    """Update a team member's role and role_title while guarding the last active admin."""
    validated_role = validate_enum(new_role, tuple(ROLE_TITLES.keys()), "role")
    conn = get_db()
    cur = conn.cursor()
    target = cur.execute("SELECT id, role FROM users WHERE id = ?", (target_user_id,)).fetchone()
    if not target:
        conn.close()
        return None

    if target["role"] == "admin" and validated_role != "admin":
        admin_count = cur.execute("SELECT COUNT(*) FROM users WHERE role = 'admin' AND COALESCE(is_active, 1) = 1").fetchone()[0]
        if admin_count <= 1:
            conn.close()
            raise APIError("Cannot demote the last active platform administrator", status_code=409, code="last_admin_protected")

    cur.execute(
        "UPDATE users SET role = ?, role_title = ? WHERE id = ?",
        (validated_role, ROLE_TITLES[validated_role], target_user_id),
    )
    conn.commit()
    conn.close()
    return get_safe_user(target_user_id)


def deactivate_member(target_user_id: str, actor_user_id: str) -> Optional[Dict[str, Any]]:
    """Deactivate a user account and revoke all of their active sessions."""
    if target_user_id == actor_user_id:
        raise APIError("Administrators cannot deactivate their own active account", status_code=400, code="self_deactivation_denied")

    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT id FROM users WHERE id = ?", (target_user_id,)).fetchone()
    if not row:
        conn.close()
        return None
    cur.execute("UPDATE users SET is_active = 0 WHERE id = ?", (target_user_id,))
    conn.commit()
    conn.close()

    revoke_all_user_sessions(target_user_id)
    return get_safe_user(target_user_id)


def update_own_profile(
    user_id: str,
    name: Optional[str] = None,
    role_title: Optional[str] = None,
    avatar_photo: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Update display name, title, initials, and avatar photo for a user."""
    existing = get_safe_user(user_id)
    if not existing:
        return None

    new_name = sanitize_text(name, max_length=120) if name is not None else existing["name"]
    if not new_name:
        new_name = existing["name"]
    initials = "".join([part[0].upper() for part in new_name.split() if part])[:2] or existing["initials"]
    new_title = sanitize_text(role_title, max_length=120) if role_title is not None else existing["role_title"]
    new_photo = sanitize_text(avatar_photo, max_length=400) if avatar_photo is not None else existing["avatar_photo"]

    conn = get_db()
    conn.execute(
        "UPDATE users SET name = ?, initials = ?, role_title = ?, avatar_photo = ? WHERE id = ?",
        (new_name, initials, new_title, new_photo, user_id),
    )
    conn.commit()
    conn.close()
    return get_safe_user(user_id)
