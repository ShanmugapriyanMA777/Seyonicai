"""Agent 09: Remediation Advisor — produce 12-field Level 2 advisory plans with zero execution authority."""

import time
import uuid
from typing import Any, Dict
from sqlalchemy.orm import Session

from backend.agents.common import record_step
from backend.orchestration.state import InvestigationState
from backend.recommendations.advisor import generate_remediation_advisory


def agent_09_remediation_advisor(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Generate corrective options, technical explanation, risks, impact, validation, and rollback plans."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    diagnosis = state.get("root_cause_diagnosis", {})
    confidence = state.get("confidence_assessment", {})
    dep_graph = state.get("dependency_graph") or {}
    affected = [n["id"] for n in dep_graph.get("nodes", [])] or sig.get("affected_services", [sig["service_name"]])

    advisory = generate_remediation_advisory(
        failure_domain=state.get("failure_domain", "unknown_failure_class"),
        diagnosis=diagnosis,
        severity=state.get("severity", "MEDIUM"),
        affected_services=affected,
        confidence=confidence,
        evidence_records=state.get("evidence_records", []),
    )

    rec_id = f"REC-{uuid.uuid4().hex[:10].upper()}"
    selected_recommendation = {
        "recommendation_id": rec_id,
        "recommended_action": advisory["recommended_action"],
        "technical_explanation": advisory["technical_explanation"],
        "affected_components": advisory["affected_components"],
        "preconditions": advisory["preconditions"],
        "missing_information": advisory["missing_information"],
        "execution_permitted": False,
    }
    risk_assessment = {
        "risk_severity": advisory["risk_severity"],
        "potential_risks": advisory["potential_risks"],
        "mitigation_notes": advisory["preconditions"],
    }
    impact_assessment = {
        "expected_impact": advisory["expected_impact"],
        "business_impact": advisory["business_impact"],
        "technical_impact": advisory["technical_explanation"],
        "affected_components": advisory["affected_components"],
    }
    validation_plan = {
        "validation_steps": advisory["validation_plan"],
        "success_criteria": advisory["success_criteria"],
    }
    rollback_plan = {
        "rollback_steps": advisory["rollback_plan"],
        "rollback_triggers": advisory["rollback_triggers"],
    }

    updates = record_step(
        state,
        agent_name="Agent 09: Remediation Advisor",
        step_order=9,
        started=t0,
        input_summary=f"Diagnosis={diagnosis.get('status')}, Domain={state.get('failure_domain')}",
        output_summary=(
            f"Prepared non-executable remediation advisory ({advisory['risk_severity']} risk, "
            f"{len(advisory['validation_plan'])} validation steps, {len(advisory['rollback_plan'])} rollback steps)"
        ),
        reasoning_note="Generated 12-part advisory remediation plan, risk/impact assessment, validation criteria, and rollback triggers.",
        tokens_used=180,
    )
    updates["remediation_options"] = advisory.get("remediation_options", [])
    updates["remediation_advisory"] = advisory
    updates["selected_recommendation"] = selected_recommendation
    updates["risk_assessment"] = risk_assessment
    updates["impact_assessment"] = impact_assessment
    updates["validation_plan"] = validation_plan
    updates["rollback_plan"] = rollback_plan
    return updates
