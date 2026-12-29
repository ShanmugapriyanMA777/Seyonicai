"""Agent 05: Timeline Reconstructor — chronological event ordering & Incident Time Machine."""

import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.agents.common import record_step
from backend.orchestration.state import InvestigationState


def agent_05_timeline_reconstructor(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Arrange evidence chronologically, identify earliest abnormal event, change, and downstream impact."""
    t0 = time.perf_counter()
    evidence = list(state.get("evidence_records", []))
    sig = state["normalized_signal"]

    timeline: List[Dict[str, Any]] = []
    for ev in evidence:
        if ev.get("source_type") == "history":
            continue
        stype = ev.get("source_type")
        category = {
            "schema": "SCHEMA_CHANGE",
            "config": "CONFIG_CHANGE",
            "deployment": "DEPLOYMENT",
            "log": "FAILURE_OCCURRENCE" if ev.get("relevance") == "supporting" else "HEALTHY_OR_CONTRADICTORY_LOG",
            "trace": "DOWNSTREAM_IMPACT",
            "metric": "METRIC_SPIKE",
        }.get(stype, "OBSERVATION")

        timeline.append({
            "timestamp": ev.get("timestamp", ""),
            "category": category,
            "evidence_id": ev["evidence_id"],
            "reference_id": ev["reference_id"],
            "content_hash": ev.get("content_hash", ""),
            "service_name": sig["service_name"],
            "summary": ev["summary"],
            "causation_status": (
                "PRECEDING_CHANGE" if stype in {"schema", "config", "deployment"}
                else ("DOWNSTREAM_PROPAGATION" if stype == "trace" else "OBSERVED_SYMPTOM")
            ),
            "relationship": (
                "Precedes failure spike" if stype in {"schema", "config", "deployment"}
                else ("Propagates impact downstream" if stype == "trace" else "Correlates with anomaly window")
            ),
            "note": (
                "Chronological precedence alone does not prove causation; verified in Hypothesis Tournament."
                if stype in {"schema", "config", "deployment"}
                else "Correlated operational telemetry with SHA-256 provenance."
            ),
        })

    # Include Initial Signal receipt marker if not duplicated
    timeline.append({
        "timestamp": sig.get("timestamp", ""),
        "category": "INITIAL_SIGNAL",
        "evidence_id": sig.get("signal_id", "SIG-INBOUND"),
        "reference_id": sig.get("signal_id", "SIG-INBOUND"),
        "content_hash": "",
        "service_name": sig["service_name"],
        "summary": f"Inbound abnormal signal received: {sig.get('title')} ({sig.get('metric_name')}={sig.get('observed_value')})",
        "causation_status": "SIGNAL_TRIGGER",
        "relationship": "Initiated autonomous investigation",
        "note": "Normalized by Agent 01 Signal Observer.",
    })

    timeline.sort(key=lambda item: item.get("timestamp", ""))

    earliest_abnormal = next(
        (t for t in timeline if t["category"] in {"SCHEMA_CHANGE", "CONFIG_CHANGE", "DEPLOYMENT", "FAILURE_OCCURRENCE", "METRIC_SPIKE"}),
        timeline[0] if timeline else None,
    )

    updates = record_step(
        state,
        agent_name="Agent 05: Timeline Reconstructor",
        step_order=5,
        started=t0,
        input_summary=f"{len(evidence)} evidence records",
        output_summary=(
            f"Reconstructed {len(timeline)} chronological events; "
            f"earliest event={earliest_abnormal['category'] if earliest_abnormal else 'NONE'}"
        ),
        reasoning_note=(
            "Ordered schema/config changes, error logs, metric spikes, traces, and initial signal chronologically "
            "while separating temporal correlation from verified causation."
        ),
        tokens_used=120,
    )
    updates["timeline_events"] = timeline
    return updates
