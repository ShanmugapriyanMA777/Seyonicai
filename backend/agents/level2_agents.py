"""Level 02 Agents (09-10): Remediation Advisor and Approval Package Generator."""

import time
import uuid
from typing import Any, Dict
from sqlalchemy.orm import Session

from backend.agents.level1_agents import _record_step
from backend.approval.generator import build_approval_package
from backend.orchestration.state import InvestigationState
from backend.recommendations.advisor import generate_remediation_advisory


def agent_09_remediation_advisor(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Agent 09: Produce technical remediation advisory, risks, prerequisites, validation, and rollback."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    diagnosis = state.get("root_cause_diagnosis", {})
    confidence = state.get("confidence_assessment", {})
    advisory = generate_remediation_advisory(
        failure_domain=state.get("failure_domain", "unknown_failure_class"),
        diagnosis=diagnosis,
        severity=state.get("severity", "MEDIUM"),
        affected_services=sig.get("affected_services", [sig["service_name"]]),
        confidence=confidence,
    )

    updates = _record_step(
        state,
        agent_name="Agent 09: Remediation Advisor",
        step_order=9,
        started=t0,
        input_summary=f"Diagnosis={diagnosis.get('status')}, Domain={state.get('failure_domain')}",
        output_summary=f"Prepared non-executable remediation advisory with {len(advisory.get('technical_risks', []))} risks and rollback plan",
        reasoning_note="Generated advisory-only remediation plan, risk evaluation, validation steps, and rollback considerations.",
        tokens_used=180,
    )
    updates["remediation_advisory"] = advisory
    return updates


def agent_10_approval_package_generator(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Agent 10: Assemble approval_package.json and approval_report.md for human decision."""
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

    updates = _record_step(
        state,
        agent_name="Agent 10: Approval Package Generator",
        step_order=10,
        started=t0,
        input_summary=f"Incident={state['incident_id']}, Evidence={len(state.get('evidence_records', []))}",
        output_summary=f"Generated JSON + Markdown Approval Package {pkg_id} (awaiting human decision)",
        reasoning_note=f"Compiled human-approval package {pkg_id} with zero operational execution hooks.",
        tokens_used=140,
    )
    updates["approval_package_json"] = built["package_json"]
    updates["approval_report_markdown"] = built["report_markdown"]
    return updates
