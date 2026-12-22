"""Role-Based Access Control (RBAC) enforcement for read-only and approval operations."""

from typing import Dict, FrozenSet

from backend.security.guardrails import ReadOnlyPolicyError

ROLE_PERMISSIONS: Dict[str, FrozenSet[str]] = {
    "SRE_APPROVER": frozenset({
        "read:telemetry",
        "read:incidents",
        "trigger:investigation",
        "record:approval_decision",
        "read:audit",
        "read:security_policy",
    }),
    "INVESTIGATOR_VIEWER": frozenset({
        "read:telemetry",
        "read:incidents",
        "trigger:investigation",
        "read:audit",
        "read:security_policy",
    }),
    "SECURITY_AUDITOR": frozenset({
        "read:telemetry",
        "read:incidents",
        "read:audit",
        "read:security_policy",
    }),
}

PROHIBITED_PERMISSIONS: FrozenSet[str] = frozenset({
    "execute:remediation",
    "write:production",
    "mutate:infrastructure",
})


def authorize_action(role_name: str, permission: str) -> None:
    """Verify actor role holds the requested permission and never grants write/execution rights."""
    if permission in PROHIBITED_PERMISSIONS:
        raise ReadOnlyPolicyError(f"Permission '{permission}' is permanently prohibited in SEYONEX AI.")
    allowed = ROLE_PERMISSIONS.get(role_name)
    if allowed is None:
        raise ReadOnlyPolicyError(f"Unknown RBAC role '{role_name}'.")
    if permission not in allowed:
        raise ReadOnlyPolicyError(f"Role '{role_name}' lacks required permission '{permission}'.")
