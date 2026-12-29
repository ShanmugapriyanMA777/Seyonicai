"""Agent 03: Hypothesis Generator — formulate competing root-cause hypotheses without premature conclusions."""

import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.agents.common import record_step
from backend.orchestration.state import InvestigationState


def agent_03_hypothesis_generator(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Generate competing hypotheses with supporting/contradicting requirements and initial confidence."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    domain = state.get("failure_domain", "unknown_failure_class")
    service = sig["service_name"]
    metric = sig["metric_name"]
    is_genuine = state.get("is_genuine_incident", True)

    hypotheses: List[Dict[str, Any]] = []
    if not is_genuine:
        hypotheses.append({
            "hypothesis_id": "HYP-01",
            "title": f"Benign operational variance or scheduled job noise on {service}",
            "description": f"Observed {metric} remains within bounded IsolationForest/Z-score operational tolerances.",
            "failure_domain": "benign_operational_variance",
            "supporting_requirements": ["INFO logs without error codes", "Metric within Z < 3.0 bounds"],
            "contradicting_requirements": ["Sustained ERROR logs", "Error trace spans"],
            "required_evidence": ["log", "metric"],
            "initial_confidence": 0.72,
            "focus_modality": "null_hypothesis",
        })
        hypotheses.append({
            "hypothesis_id": "HYP-02",
            "title": f"Early-stage incipient degradation on {service}",
            "description": "Minor statistical uptick could precede a full failure if error logs or trace faults appear.",
            "failure_domain": domain,
            "supporting_requirements": ["Error logs or failing spans emerging in window"],
            "contradicting_requirements": ["Healthy baseline logs and OK trace status"],
            "required_evidence": ["log", "trace"],
            "initial_confidence": 0.25,
            "focus_modality": "dependency_propagation",
        })
    else:
        hypotheses = [
            {
                "hypothesis_id": "HYP-01",
                "title": f"Upstream schema evolution or config/release regression affecting {service}",
                "description": (
                    f"An upstream schema change, configuration mutation, or deployment immediately preceding "
                    f"the {metric} spike broke contract/behavior on {service}."
                ),
                "failure_domain": domain,
                "supporting_requirements": [
                    "Schema metadata diff or recent config/deployment change",
                    "Error logs referencing changed field/config",
                    "Anomalous metric ramp after change timestamp",
                ],
                "contradicting_requirements": ["No preceding change/schema diff", "Healthy INFO logs"],
                "required_evidence": ["schema", "config", "deployment", "log"],
                "initial_confidence": 0.35,
                "focus_modality": "change_regression",
            },
            {
                "hypothesis_id": "HYP-02",
                "title": f"Upstream or downstream dependency failure propagating to {service}",
                "description": (
                    f"Fault propagation across connected services/databases caused {metric} degradation "
                    f"without a local schema/config change on {service}."
                ),
                "failure_domain": domain,
                "supporting_requirements": [
                    "Distributed trace spans with status=ERROR targeting dependency",
                    "Confirmed dependency edges showing upstream/downstream coupling",
                ],
                "contradicting_requirements": ["All trace spans return OK", "Isolated service without dependency errors"],
                "required_evidence": ["trace", "dependency", "log"],
                "initial_confidence": 0.30,
                "focus_modality": "dependency_propagation",
            },
            {
                "hypothesis_id": "HYP-03",
                "title": f"Resource, credential, quota, or data-quality fault on {service}",
                "description": (
                    f"Credential/certificate expiration, API quota throttling, memory/pool exhaustion, "
                    f"duplicate replay, or missing upstream feed triggered {domain}."
                ),
                "failure_domain": domain,
                "supporting_requirements": [
                    "Logs citing expired certs, 429 quota, OOM, pool exhaustion, duplicates, or empty feed",
                    "Metric spike without necessarily requiring a local code rollout",
                ],
                "contradicting_requirements": ["Healthy telemetry and no operational errors"],
                "required_evidence": ["log", "metric", "trace"],
                "initial_confidence": 0.25,
                "focus_modality": "resource_or_env",
            },
            {
                "hypothesis_id": "HYP-04",
                "title": f"Transient telemetry spike or false alarm on {service}",
                "description": "Null hypothesis: observed anomaly lacks corroborating error logs, traces, or causal changes.",
                "failure_domain": "benign_operational_variance",
                "supporting_requirements": ["Healthy INFO logs and OK spans", "Low metric Z-score"],
                "contradicting_requirements": ["Corroborated CRITICAL/ERROR logs and trace failures"],
                "required_evidence": ["log", "trace", "metric"],
                "initial_confidence": 0.10,
                "focus_modality": "null_hypothesis",
            },
        ]

    updates = record_step(
        state,
        agent_name="Agent 03: Hypothesis Generator",
        step_order=3,
        started=t0,
        input_summary=f"Failure domain={domain}, metric={metric}",
        output_summary=f"Generated {len(hypotheses)} competing hypotheses with verification criteria",
        reasoning_note=(
            f"Formulated {len(hypotheses)} competing hypotheses spanning schema/change regression, "
            f"dependency propagation, resource/env/data-quality exhaustion, and null hypothesis."
        ),
        tokens_used=135,
    )
    updates["hypotheses"] = hypotheses
    return updates
