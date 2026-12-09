"""Role-Based Access Control (RBAC) permission matrix and enforcement utilities."""
from typing import Dict, List, Set

from middleware.errors import APIError

ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "admin": {
        "documents:read", "documents:write", "documents:delete",
        "agents:read", "agents:write", "agents:execute",
        "prompts:read", "prompts:write",
        "keys:manage", "tasks:read", "tasks:assign",
        "billing:manage", "users:invite", "audit:read", "system:admin",
    },
    "engineer": {
        "documents:read", "documents:write",
        "agents:read", "agents:write", "agents:execute",
        "prompts:read", "prompts:write",
        "keys:manage", "tasks:read",
    },
    "knowledge_manager": {
        "documents:read", "documents:write", "documents:delete",
        "prompts:read", "tasks:read",
    },
    "operator": {
        "documents:read",
        "agents:read", "agents:execute",
        "tasks:read", "tasks:assign",
        "audit:read",
    },
    "member": {
        "documents:read",
        "agents:read",
        "prompts:read",
        "tasks:read",
    },
}


def has_permission(role: str, permission: str) -> bool:
    """Return True if the specified role grants the requested permission."""
    perms = ROLE_PERMISSIONS.get(role, set())
    return permission in perms


def get_role_permissions(role: str) -> List[str]:
    """Return sorted list of permissions assigned to a role."""
    return sorted(ROLE_PERMISSIONS.get(role, set()))


def enforce_permission(user: dict, permission: str) -> None:
    """Raise 401/403 APIError if user is missing or lacks required permission."""
    if not user:
        raise APIError("Authentication required", status_code=401, code="unauthorized")
    role = user.get("role", "member")
    if not has_permission(role, permission):
        raise APIError(
            f"Role '{role}' lacks required permission '{permission}'",
            status_code=403,
            code="forbidden",
            details={"role": role, "required_permission": permission},
        )


def get_rbac_matrix() -> Dict[str, List[str]]:
    """Return full serializable role-to-permissions matrix."""
    return {role: sorted(perms) for role, perms in ROLE_PERMISSIONS.items()}
