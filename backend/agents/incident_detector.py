"""Agent 02: Incident Detector — statistical + Isolation Forest anomaly verification & failure classification."""

import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.agents.common import infer_failure_domain, record_step
from backend.investigation.anomaly_detector import detect_metric_anomaly
from backend.investigation.tool_registry import tool_registry
from backend.orchestration.state import InvestigationState


def agent_02_incident_detector(state: InvestigationState, db: Session) -> Dict[str, Any]:
    """Determine if signal represents a genuine incident, assign severity, and classify failure domain."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    service_name = sig["service_name"]
    metric_name = sig["metric_name"]

    metric_res = tool_registry.execute_tool(
        db,
        "query_metrics_readonly",
        {"service_name": service_name, "limit": 120},
        actor="agent:incident_detector",
        incident_id=state.get("incident_id"),
        investigation_id=state.get("investigation_id"),
    )
    tool_calls = state.get("tool_calls_count", 0) + 1

    series_values: List[float] = []
    for rec in reversed(metric_res.records):
        payload = rec.get("payload") or {}
        if payload.get("metric_name") == metric_name and payload.get("value") is not None:
            series_values.append(float(payload["value"]))

    observed = sig.get("observed_value")
    if observed is None:
        observed = series_values[-1] if series_values else 0.0

    assessment = detect_metric_anomaly(
        metric_series=series_values,
        observed_value=float(observed),
        baseline_mean_hint=sig.get("baseline_mean_hint"),
    )
    is_genuine = bool(assessment["is_genuine_incident"])
    severity = assessment["severity"]
    domain = infer_failure_domain(sig.get("raw_message_sanitized", ""), metric_name)
    if not is_genuine:
        domain = "benign_operational_variance"

    detection_confidence = round(min(0.99, max(0.35, abs(assessment.get("z_score", 0.0)) / 10.0)), 3) if is_genuine else 0.88

    detection_result = {
        "incident_status": "GENUINE_INCIDENT" if is_genuine else "FALSE_ALARM_OR_TRANSIENT",
        "severity": severity,
        "failure_domain": domain,
        "detection_confidence": detection_confidence,
        "detection_evidence": {
            "sample_count": len(series_values),
            "z_score": assessment.get("z_score"),
            "isolation_score": assessment.get("isolation_score"),
            "method": assessment.get("method"),
        },
    }

    updates = record_step(
        state,
        agent_name="Agent 02: Incident Detector",
        step_order=2,
        started=t0,
        input_summary=f"{len(series_values)} historical metric points for {service_name}.{metric_name}",
        output_summary=f"Genuine={is_genuine}, Z={assessment['z_score']}, Isolation={assessment['isolation_score']}, Domain={domain}, Severity={severity}",
        reasoning_note=(
            f"Evaluated {len(series_values)} metric samples using Z-score ({assessment['z_score']}) and "
            f"IsolationForest ({assessment['isolation_score']}). Classified as {'GENUINE INCIDENT' if is_genuine else 'FALSE ALARM / BENIGN'} ({domain})."
        ),
        tokens_used=110,
    )
    updates["anomaly_assessment"] = assessment
    updates["detection_result"] = detection_result
    updates["is_genuine_incident"] = is_genuine
    updates["failure_domain"] = domain
    updates["classification"] = domain
    updates["severity"] = severity
    updates["tool_calls_count"] = tool_calls
    return updates
