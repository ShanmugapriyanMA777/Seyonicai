"""Agent 10: Approval Package Generator — compile JSON, Markdown, and PDF-ready packages with zero execution."""

import time
import uuid
from typing import Any, Dict
from sqlalchemy.orm import Session

from backend.agents.common import record_step
from backend.approval.generator import build_approval_package
from backend.orchestration.state import InvestigationState


def agent_10_approval_package_generator(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Assemble validated diagnosis, evidence, risks, validation, and rollback into human approval package."""
    t0 = time.perf_counter()
    pkg_id = f"PKG-{uuid.uuid4().hex[:10].upper()}"
    built = build_approval_package(
        package_id=pkg_id,
        incident_id=state["incident_id"],
        investigation_id=state["investigation_id"],
        normalized_signal=state["normalized_signal"],
        failure_domain=state.get("failure_domain", "unknown_failure_class"),
        severity=state.get("severity", "MEDIUM"),
        diagnosis=state.get("root_cause_diagnosis", {}),
        evidence_records=state.get("evidence_records", []),
        confidence_assessment=state.get("confidence_assessment", {}),
        remediation_advisory=state.get("remediation_advisory", {}),
        tool_calls_count=state.get("tool_calls_count", 0),
        reasoning_trace=state.get("reasoning_trace", []),
    )

    pkg_status = built["package_json"]["status"]
    updates = record_step(
        state,
        agent_name="Agent 10: Approval Package Generator",
        step_order=10,
        started=t0,
        input_summary=f"Incident={state['incident_id']}, Evidence={len(state.get('evidence_records', []))}",
        output_summary=f"Generated {pkg_status} Package {pkg_id} (execution_permitted=False)",
        reasoning_note=f"Compiled human-approval package {pkg_id} (JSON + Markdown + PDF-ready) with zero operational execution hooks.",
        tokens_used=140,
    )
    updates["approval_package_json"] = built["package_json"]
    updates["approval_report_markdown"] = built["report_markdown"]
    updates["approval_status"] = pkg_status
    return updates
