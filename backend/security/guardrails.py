"""Non-negotiable read-only enforcement, secret masking, safe payload validation, and tool/SQL allowlisting."""

import re
from typing import Any, Dict, FrozenSet, Tuple


class ReadOnlyPolicyError(PermissionError):
    """Raised whenever an operation attempts to violate SEYONEX read-only boundaries."""


ALLOWED_ACCESS_LEVEL: str = "READ_ONLY"

PROHIBITED_ACTION_KEYWORDS: FrozenSet[str] = frozenset({
    "restart",
    "redeploy",
    "deploy",
    "delete",
    "drop",
    "truncate",
    "alter",
    "insert",
    "update",
    "upsert",
    "mutate",
    "exec",
    "execute_shell",
    "run_command",
    "kill_pod",
    "scale_deployment",
    "apply_patch",
    "write_file",
    "chmod",
    "chown",
    "grant_permission",
    "revoke_permission",
    "execute_rollback",
    "execute_remediation",
})

ALLOWED_TOOL_NAMES: FrozenSet[str] = frozenset({
    "query_logs_readonly",
    "query_metrics_readonly",
    "query_traces_readonly",
    "inspect_config_readonly",
    "inspect_deployments_readonly",
    "inspect_schema_metadata_readonly",
    "search_historical_incidents_readonly",
    "inspect_service_dependencies_readonly",
    "execute_select_query_readonly",
})

_SQL_FORBIDDEN_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|REPLACE|MERGE|GRANT|REVOKE|EXEC|EXECUTE|CALL|ATTACH|DETACH|PRAGMA\s+\w+\s*=)\b",
    re.IGNORECASE,
)

_SECRET_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9\-._~+/]+=*"), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"(?i)(api[_-]?key|secret|password|passwd|token|client_secret|access_token)\s*[:=]\s*['\"]?([A-Za-z0-9_\-./+=]{6,})['\"]?"), r"\1=[REDACTED]"),
    (re.compile(r"\bAIza[0-9A-Za-z\-_]{20,}\b"), "[REDACTED_GCP_KEY]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
)

_PII_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED_CARD]"),
)


def validate_sql_select_only(sql: str) -> str:
    """Ensure SQL statements are strictly SELECT/WITH read-only queries with no stacked statements."""
    cleaned = sql.strip()
    if not cleaned:
        raise ReadOnlyPolicyError("Empty SQL query rejected.")
    stripped_trailing = cleaned.rstrip(";").strip()
    if ";" in stripped_trailing:
        raise ReadOnlyPolicyError("Stacked SQL statements are prohibited in read-only mode.")
    upper_head = stripped_trailing.lstrip("(").upper()
    if not (upper_head.startswith("SELECT") or upper_head.startswith("WITH")):
        raise ReadOnlyPolicyError("Only SELECT or WITH read-only SQL queries are permitted.")
    match = _SQL_FORBIDDEN_RE.search(stripped_trailing)
    if match:
        raise ReadOnlyPolicyError(f"Prohibited SQL keyword detected: {match.group(1)}")
    return stripped_trailing


def validate_http_method(method: str) -> str:
    """Ensure external observability calls only use read-only HTTP methods."""
    normalized = method.strip().upper()
    if normalized not in {"GET", "HEAD"}:
        raise ReadOnlyPolicyError(f"HTTP method '{normalized}' blocked. Only GET/HEAD permitted.")
    return normalized


def validate_tool_read_only(tool_name: str, access_level: str, args: Dict[str, Any] | None = None) -> None:
    """Verify tool is allowlisted, marked READ_ONLY, and args contain no prohibited mutation intent."""
    if tool_name not in ALLOWED_TOOL_NAMES:
        raise ReadOnlyPolicyError(f"Tool '{tool_name}' is not in the SEYONEX read-only allowlist.")
    if access_level != ALLOWED_ACCESS_LEVEL:
        raise ReadOnlyPolicyError(f"Tool '{tool_name}' has invalid access_level '{access_level}'.")
    if args:
        serialized = str(args).lower()
        for keyword in PROHIBITED_ACTION_KEYWORDS:
            if re.search(rf"\b{re.escape(keyword)}\b", serialized):
                if any(k in {"action", "operation", "command", "method", "mutation"} for k in args.keys()):
                    raise ReadOnlyPolicyError(
                        f"Prohibited operational keyword '{keyword}' detected in tool invocation."
                    )


def mask_secrets_and_pii(value: Any) -> Any:
    """Recursively mask secrets and PII in strings, dicts, and lists."""
    if isinstance(value, str):
        masked = value
        for pattern, replacement in _SECRET_PATTERNS:
            masked = pattern.sub(replacement, masked)
        for pattern, replacement in _PII_PATTERNS:
            masked = pattern.sub(replacement, masked)
        return masked
    if isinstance(value, dict):
        sanitized_dict = {}
        for k, v in value.items():
            lower_k = str(k).lower()
            if any(s in lower_k for s in ("password", "secret", "private_key", "access_token", "api_key", "auth_header")):
                sanitized_dict[k] = "[REDACTED]"
            else:
                sanitized_dict[k] = mask_secrets_and_pii(v)
        return sanitized_dict
    if isinstance(value, list):
        return [mask_secrets_and_pii(item) for item in value]
    return value


def get_readonly_policy_status() -> Dict[str, Any]:
    """Return verifiable read-only security posture metadata."""
    return {
        "read_only_mode": True,
        "allow_remediation_execution": False,
        "allowed_http_methods": ["GET", "HEAD"],
        "sql_policy": "SELECT_AND_WITH_ONLY",
        "allowlisted_tools": sorted(ALLOWED_TOOL_NAMES),
        "prohibited_actions": sorted(PROHIBITED_ACTION_KEYWORDS),
        "prompt_injection_defense": "ACTIVE",
        "secret_and_pii_masking": "ACTIVE",
        "database_execution_constraint": "ck_approval_never_executes (executed_remediation = false)",
    }
