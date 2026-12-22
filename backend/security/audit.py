"""Immutable read-operation and security policy audit logger."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from backend.database.models import AuditLog
from backend.security.guardrails import mask_secrets_and_pii


def record_audit_event(
    db: Session,
    actor: str,
    action_type: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    tool_name: Optional[str] = None,
    policy_check_passed: bool = True,
    details: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Persist a read-only audit record with secret/PII masking."""
    entry = AuditLog(
        audit_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
        actor=actor,
        action_type=action_type,
        resource_type=resource_type,
        resource_id=resource_id,
        access_mode="READ_ONLY",
        tool_name=tool_name,
        policy_check_passed=policy_check_passed,
        details_json=mask_secrets_and_pii(details or {}),
        timestamp=datetime.now(timezone.utc),
    )
    db.add(entry)
    db.flush()
    return entry
