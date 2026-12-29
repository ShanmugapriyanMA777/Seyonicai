"""Agent 07: Root Cause Intelligence — Hypothesis Tournament, Causal Chain & Calibrated Confidence."""

import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.agents.common import record_step
from backend.diagnosis.confidence import compute_calibrated_confidence
from backend.orchestration.state import InvestigationState


def agent_07_root_cause_intelligence(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Compare competing hypotheses, reconstruct causal chain, and compute calibrated confidence."""
    t0 = time.perf_counter()
    hypotheses = list(state.get("hypotheses", []))
    evidence = list(state.get("evidence_records", []))
    timeline = list(state.get("timeline_events", []))
    dep_graph = dict(state.get("dependency_graph") or {})
    anomaly = dict(state.get("anomaly_assessment") or {})
    missing_sources = list(state.get("missing_sources", []))
    is_genuine = bool(state.get("is_genuine_incident", True))
    sig = state["normalized_signal"]

    schema_evs = [e for e in evidence if e.get("source_type") == "schema"]
    change_evs = [e for e in evidence if e.get("source_type") in {"schema", "config", "deployment"}]
    log_evs = [e for e in evidence if e.get("source_type") == "log"]
    trace_evs = [e for e in evidence if e.get("source_type") == "trace"]
    metric_evs = [e for e in evidence if e.get("source_type") == "metric"]

    supporting_all = [e for e in evidence if e.get("relevance") == "supporting"]
    contradictory_all = [e for e in evidence if e.get("relevance") == "contradictory"]

    scored_hypotheses: List[Dict[str, Any]] = []
    for hyp in hypotheses:
        modality = hyp.get("focus_modality", "")
        sup_ids: List[str] = []
        con_ids: List[str] = []
        missing_ev: List[str] = []

        if modality == "change_regression":
            sup_ids = [e["evidence_id"] for e in schema_evs + change_evs + log_evs + metric_evs if e["relevance"] == "supporting"]
            sup_ids = list(dict.fromkeys(sup_ids))
            con_ids = [e["evidence_id"] for e in contradictory_all]
            if not change_evs:
                missing_ev.append("Preceding schema, config, or deployment change metadata")
            temporal = 0.94 if (change_evs and timeline) else 0.30
            dep_score = 0.85 if dep_graph.get("edges") else 0.45
            raw_score = (0.48 if change_evs else 0.10) + 0.11 * min(4, len(sup_ids)) - 0.18 * len(con_ids)
        elif modality == "dependency_propagation":
            sup_ids = [e["evidence_id"] for e in trace_evs + log_evs if e["relevance"] == "supporting"]
            con_ids = [e["evidence_id"] for e in contradictory_all]
            if not trace_evs:
                missing_ev.append("Distributed trace error spans")
            if not dep_graph.get("edges"):
                missing_ev.append("Confirmed dependency topology edges")
            temporal = 0.76 if trace_evs else 0.30
            dep_score = 0.90 if dep_graph.get("edges") else 0.25
            raw_score = (0.32 if (any(e["relevance"] == "supporting" for e in trace_evs) and dep_graph.get("edges")) else 0.12) + 0.10 * min(3, len(sup_ids)) - 0.16 * len(con_ids)
        elif modality == "resource_or_env":
            sup_ids = [e["evidence_id"] for e in log_evs + metric_evs + trace_evs if e["relevance"] == "supporting"]
            con_ids = [e["evidence_id"] for e in contradictory_all]
            if not log_evs:
                missing_ev.append("Error logs confirming resource/quota/credential/data fault")
            temporal = 0.80 if (log_evs and metric_evs) else 0.35
            dep_score = 0.65 if dep_graph.get("edges") else 0.40
            base_w = 0.50 if (not change_evs and any(e["relevance"] == "supporting" for e in log_evs)) else 0.28
            raw_score = base_w + 0.11 * min(3, len(sup_ids)) - 0.18 * len(con_ids)
        else:
            # Null hypothesis / benign operational variance
            sup_ids = [e["evidence_id"] for e in evidence if (not is_genuine and e["relevance"] == "supporting")]
            con_ids = [e["evidence_id"] for e in evidence if (is_genuine and e["relevance"] == "supporting")]
            raw_score = 0.88 if not is_genuine else (0.45 if len(contradictory_all) >= 2 else 0.10)
            temporal = 0.85 if not is_genuine else 0.15
            dep_score = 0.70 if not is_genuine else 0.20

        score = round(max(0.05, min(0.96, raw_score)), 4)
        scored_hypotheses.append({
            **hyp,
            "supporting_evidence_ids": sup_ids,
            "contradictory_evidence_ids": con_ids,
            "missing_evidence": sorted(set(missing_ev + missing_sources)),
            "temporal_consistency": round(temporal, 4),
            "dependency_consistency": round(dep_score, 4),
            "confidence_score": score,
        })

    scored_hypotheses.sort(key=lambda h: h["confidence_score"], reverse=True)
    for idx, h in enumerate(scored_hypotheses, start=1):
        h["rank"] = idx
        h["status"] = "selected" if idx == 1 else "rejected"

    winner = scored_hypotheses[0] if scored_hypotheses else None
    runner_up = scored_hypotheses[1] if len(scored_hypotheses) > 1 else None

    confidence = compute_calibrated_confidence(
        evidence_records=evidence,
        anomaly_assessment=anomaly,
        timeline_events=timeline,
        dependency_graph=dep_graph,
        winning_hypothesis=winner,
        runner_up_hypothesis=runner_up,
        missing_sources=missing_sources,
    )

    cited_ids = winner["supporting_evidence_ids"] if winner else []
    ev_map = {e["evidence_id"]: e for e in evidence}
    cited_snippets = [f"[{eid}] {ev_map[eid]['summary']}" for eid in cited_ids if eid in ev_map]

    # Detect severe evidence conflict (contradictory evidence weakens certainty)
    has_material_conflict = len(contradictory_all) >= 2 or (
        len(contradictory_all) >= 1 and len(supporting_all) <= 2
    )

    causal_chain: List[Dict[str, str]] = []
    if not is_genuine:
        status = "FALSE_ALARM"
        probable_root_cause = (
            f"False alarm / benign operational variance on {sig['service_name']}. "
            f"Statistical Z-score ({anomaly.get('z_score')}) and IsolationForest ({anomaly.get('isolation_score')}) "
            f"remained within operational baseline."
        )
        causal_chain = [
            {"step": "1", "stage": "Signal Observed", "detail": sig.get("title", ""), "evidence_id": sig.get("signal_id", "SIG")},
            {"step": "2", "stage": "ML Baseline Check", "detail": f"Z={anomaly.get('z_score')}; classified as benign variance", "evidence_id": cited_ids[0] if cited_ids else "ML"},
        ]
    elif confidence["classification"] == "INCONCLUSIVE" or not cited_ids or has_material_conflict:
        status = "INCONCLUSIVE"
        reason = (
            "conflicting evidence across logs, metrics, and traces"
            if has_material_conflict
            else f"missing {', '.join(missing_sources) or 'multi-modal corroboration'}"
        )
        probable_root_cause = (
            f"INCONCLUSIVE – ADDITIONAL EVIDENCE REQUIRED: Available evidence on {sig['service_name']} "
            f"cannot reliably establish root cause due to {reason}."
        )
        if winner:
            winner["status"] = "inconclusive"
        causal_chain = [
            {"step": "1", "stage": "Anomaly Detected", "detail": f"{sig['metric_name']} anomaly on {sig['service_name']}", "evidence_id": metric_evs[0]["evidence_id"] if metric_evs else "N/A"},
            {"step": "2", "stage": "Evidence Conflict / Gap", "detail": probable_root_cause, "evidence_id": contradictory_all[0]["evidence_id"] if contradictory_all else "MISSING"},
        ]
    else:
        status = "CONFIRMED" if confidence["classification"] == "HIGH" else "PROBABLE"
        lead_schema = next((ev_map[eid] for eid in cited_ids if eid in ev_map and ev_map[eid]["source_type"] == "schema"), None)
        lead_change = next((ev_map[eid] for eid in cited_ids if eid in ev_map and ev_map[eid]["source_type"] in {"config", "deployment"}), None)
        lead_log = next((ev_map[eid] for eid in cited_ids if eid in ev_map and ev_map[eid]["source_type"] == "log"), None)
        lead_metric = next((ev_map[eid] for eid in cited_ids if eid in ev_map and ev_map[eid]["source_type"] == "metric"), None)
        lead_trace = next((ev_map[eid] for eid in cited_ids if eid in ev_map and ev_map[eid]["source_type"] == "trace"), None)

        if lead_schema and lead_log:
            probable_root_cause = f"{lead_schema['summary']} -> resulted in {lead_log['summary']}."
        elif lead_change and lead_log:
            probable_root_cause = f"{lead_change['summary']} -> resulted in {lead_log['summary']}."
        elif lead_log:
            probable_root_cause = f"{winner['title']}: {lead_log['summary']}."
        else:
            probable_root_cause = winner["description"]

        step_num = 1
        if lead_schema:
            causal_chain.append({"step": str(step_num), "stage": "Upstream Schema Change", "detail": lead_schema["summary"], "evidence_id": lead_schema["evidence_id"]})
            step_num += 1
        if lead_change:
            causal_chain.append({"step": str(step_num), "stage": "Change / Deployment Event", "detail": lead_change["summary"], "evidence_id": lead_change["evidence_id"]})
            step_num += 1
        if lead_log:
            causal_chain.append({"step": str(step_num), "stage": "Transformation / Runtime Fault", "detail": lead_log["summary"], "evidence_id": lead_log["evidence_id"]})
            step_num += 1
        if lead_metric:
            causal_chain.append({"step": str(step_num), "stage": "Service Outage / Metric Spike", "detail": lead_metric["summary"], "evidence_id": lead_metric["evidence_id"]})
            step_num += 1
        if lead_trace or dep_graph.get("downstream_services"):
            detail = (
                lead_trace["summary"]
                if lead_trace
                else f"Downstream services impacted: {', '.join(dep_graph.get('downstream_services', []))}"
            )
            causal_chain.append({"step": str(step_num), "stage": "Downstream Propagation", "detail": detail, "evidence_id": lead_trace["evidence_id"] if lead_trace else "DEP-GRAPH"})

    causal_explanation = (
        f"Diagnosis status: {status}. Calibrated confidence: {confidence['overall_score']} ({confidence['classification']}). "
        + ("Cited evidence: " + " | ".join(cited_snippets) if cited_snippets else "Insufficient supporting evidence retrieved.")
    )

    diagnosis = {
        "status": status,
        "probable_root_cause": probable_root_cause,
        "causal_chain": causal_chain,
        "causal_explanation": causal_explanation,
        "cited_evidence_ids": cited_ids,
        "supporting_evidence": [ev_map[eid] for eid in cited_ids if eid in ev_map],
        "contradictory_evidence_ids": [e["evidence_id"] for e in contradictory_all],
        "alternative_explanations": [
            {"hypothesis_id": h["hypothesis_id"], "title": h["title"], "score": h["confidence_score"]}
            for h in scored_hypotheses[1:]
        ],
        "rejected_hypotheses": [
            {"hypothesis_id": h["hypothesis_id"], "title": h["title"], "score": h["confidence_score"], "missing": h.get("missing_evidence", [])}
            for h in scored_hypotheses[1:]
        ],
        "missing_information": sorted(set((winner["missing_evidence"] if winner else []) + missing_sources)),
    }

    updates = record_step(
        state,
        agent_name="Agent 07: Root Cause Intelligence",
        step_order=7,
        started=t0,
        input_summary=f"Ranked {len(scored_hypotheses)} hypotheses against {len(evidence)} evidence items",
        output_summary=f"Status={status}, Confidence={confidence['overall_score']} ({confidence['classification']}), Citations={len(cited_ids)}",
        reasoning_note=(
            f"Completed Hypothesis Tournament across {len(scored_hypotheses)} hypotheses with calibrated confidence "
            f"{confidence['overall_score']} ({confidence['classification']}) and {len(causal_chain)}-step causal chain."
        ),
        tokens_used=210,
    )
    updates["hypotheses"] = scored_hypotheses
    updates["root_cause_diagnosis"] = diagnosis
    updates["confidence_assessment"] = confidence
    updates["missing_information"] = diagnosis["missing_information"]
    return updates
