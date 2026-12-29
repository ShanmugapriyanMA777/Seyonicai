"""Central LangGraph orchestrator for SEYONEX AI (Level 01 + Level 02) with full DB persistence & OTel/Prometheus."""

import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from backend.agents.approval_package_generator import agent_10_approval_package_generator
from backend.agents.dependency_analyst import agent_06_dependency_analyst
from backend.agents.evidence_investigator import agent_04_evidence_investigator
from backend.agents.evidence_validator import agent_08_evidence_validator
from backend.agents.hypothesis_generator import agent_03_hypothesis_generator
from backend.agents.incident_detector import agent_02_incident_detector
from backend.agents.remediation_advisor import agent_09_remediation_advisor
from backend.agents.root_cause_intelligence import agent_07_root_cause_intelligence
from backend.agents.signal_observer import agent_01_signal_observer
from backend.agents.timeline_reconstructor import agent_05_timeline_reconstructor
from backend.config import get_settings
from backend.database.models import (
    AgentExecution,
    Anomaly,
    ApprovalPackage,
    ConfidenceAssessment,
    DependencyRelationship,
    DiagnosisReport,
    EvidenceRecord,
    ImpactAssessment,
    Incident,
    IncidentTimelineEvent,
    Investigation,
    MonitoredService,
    RemediationRecommendation,
    RiskAssessment,
    RollbackPlan,
    RootCauseHypothesis,
    Signal,
    ValidationPlan,
)
from backend.intelligence.observability_telemetry import (
    INVESTIGATION_DURATION_SECONDS,
    INVESTIGATIONS_TOTAL,
    trace_span,
)
from backend.orchestration.state import InvestigationState
from backend.security.audit import record_audit_event

ProgressCallback = Optional[Callable[[Dict[str, Any]], None]]


def build_investigation_graph(db: Session, on_progress: ProgressCallback = None):
    """Compile the LangGraph multi-agent workflow with conditional validation routing and retry boundaries."""

    def _wrap(node_fn, agent_label: str):
        def _inner(state: InvestigationState) -> Dict[str, Any]:
            if on_progress:
                on_progress({
                    "type": "agent_started",
                    "investigation_id": state.get("investigation_id"),
                    "incident_id": state.get("incident_id"),
                    "agent": agent_label,
                })
            with trace_span(f"agent.{agent_label}", {
                "incident_id": str(state.get("incident_id", "")),
                "investigation_id": str(state.get("investigation_id", "")),
            }):
                result = node_fn(state, db)
            if on_progress:
                on_progress({
                    "type": "agent_completed",
                    "investigation_id": state.get("investigation_id"),
                    "incident_id": state.get("incident_id"),
                    "agent": agent_label,
                    "executions_count": len(result.get("agent_executions", [])),
                })
            return result
        return _inner

    def _route_after_validation(state: InvestigationState) -> str:
        val_status = (state.get("validation_result") or {}).get("status", "INCONCLUSIVE")
        if val_status == "NEEDS_MORE_EVIDENCE" and state.get("retry_count", 0) <= state.get("max_retries", 2):
            return "retry_evidence"
        if state.get("level", "LEVEL_02") == "LEVEL_01":
            return "finish_level_01"
        return "proceed_level_02"

    graph = StateGraph(InvestigationState)

    graph.add_node("signal_observer", _wrap(agent_01_signal_observer, "Agent 01: Signal Observer"))
    graph.add_node("incident_detector", _wrap(agent_02_incident_detector, "Agent 02: Incident Detector"))
    graph.add_node("hypothesis_generator", _wrap(agent_03_hypothesis_generator, "Agent 03: Hypothesis Generator"))
    graph.add_node("evidence_investigator", _wrap(agent_04_evidence_investigator, "Agent 04: Evidence Investigator"))
    graph.add_node("timeline_reconstructor", _wrap(agent_05_timeline_reconstructor, "Agent 05: Timeline Reconstructor"))
    graph.add_node("dependency_analyst", _wrap(agent_06_dependency_analyst, "Agent 06: Dependency Analyst"))
    graph.add_node("root_cause_intelligence", _wrap(agent_07_root_cause_intelligence, "Agent 07: Root Cause Intelligence"))
    graph.add_node("evidence_validator", _wrap(agent_08_evidence_validator, "Agent 08: Evidence Validator"))
    graph.add_node("remediation_advisor", _wrap(agent_09_remediation_advisor, "Agent 09: Remediation Advisor"))
    graph.add_node("approval_package_generator", _wrap(agent_10_approval_package_generator, "Agent 10: Approval Package Generator"))

    graph.set_entry_point("signal_observer")
    graph.add_edge("signal_observer", "incident_detector")
    graph.add_edge("incident_detector", "hypothesis_generator")
    graph.add_edge("hypothesis_generator", "evidence_investigator")
    graph.add_edge("evidence_investigator", "timeline_reconstructor")
    graph.add_edge("timeline_reconstructor", "dependency_analyst")
    graph.add_edge("dependency_analyst", "root_cause_intelligence")
    graph.add_edge("root_cause_intelligence", "evidence_validator")

    graph.add_conditional_edges(
        "evidence_validator",
        _route_after_validation,
        {
            "retry_evidence": "evidence_investigator",
            "finish_level_01": END,
            "proceed_level_02": "remediation_advisor",
        },
    )

    graph.add_edge("remediation_advisor", "approval_package_generator")
    graph.add_edge("approval_package_generator", END)

    return graph.compile()


def _parse_iso_dt(raw: Optional[str]) -> datetime:
    if not raw:
        return datetime.now(timezone.utc)
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return datetime.now(timezone.utc)


def run_autonomous_investigation(
    db: Session,
    signal: Dict[str, Any],
    level: str = "LEVEL_02",
    actor: str = "sre.lead",
    on_progress: ProgressCallback = None,
) -> Dict[str, Any]:
    """Execute full LangGraph Level 01 (or Level 01+02) investigation and persist all artifacts."""
    settings = get_settings()
    t_start = time.perf_counter()
    incident_id = signal.get("incident_id") or f"SEY-INC-{uuid.uuid4().hex[:6].upper()}"
    investigation_id = f"INV-{uuid.uuid4().hex[:10].upper()}"
    is_sim = bool(signal.get("is_simulated", True))
    svc_name = str(signal.get("service_name") or "unknown-service")
    signal_id = str(signal.get("signal_id") or f"SIG-{uuid.uuid4().hex[:10].upper()}")

    # Persist Signal row upfront if missing
    sig_row = db.query(Signal).filter(Signal.signal_id == signal_id).first()
    if not sig_row:
        sig_row = Signal(
            signal_id=signal_id,
            title=str(signal.get("title") or f"Abnormal Signal on {svc_name}"),
            source=str(signal.get("source") or "external_signal"),
            service_name=svc_name,
            metric_name=str(signal.get("metric_name") or "error_rate_pct"),
            observed_value=float(signal["observed_value"]) if signal.get("observed_value") is not None else None,
            baseline_mean=float(signal["baseline_mean"]) if signal.get("baseline_mean") is not None else None,
            signal_timestamp=_parse_iso_dt(signal.get("timestamp")),
            raw_message=str(signal.get("raw_message") or ""),
            normalized_payload=signal,
            is_simulated=is_sim,
        )
        db.add(sig_row)
        db.flush()

    # Create or load Incident record upfront so foreign keys are satisfied during tool calls
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        incident = Incident(
            incident_id=incident_id,
            signal_ref_id=signal_id,
            title=str(signal.get("title") or f"Abnormal Signal on {svc_name}"),
            summary=str(signal.get("raw_message") or f"Abnormal metric {signal.get('metric_name')}"),
            signal_source=str(signal.get("source") or "external_signal"),
            affected_services=signal.get("affected_services") or [svc_name],
            failure_domain="classifying",
            severity="MEDIUM",
            status="INVESTIGATING",
            is_simulated=is_sim,
            detected_at=datetime.now(timezone.utc),
            raw_signal_json=signal,
        )
        db.add(incident)
        db.flush()

    existing_versions = db.query(Investigation).filter(Investigation.incident_id == incident_id).count()
    inv_row = Investigation(
        investigation_id=investigation_id,
        incident_id=incident_id,
        version=existing_versions + 1,
        level=level,
        status="RUNNING",
        current_agent="Agent 01: Signal Observer",
        started_at=datetime.now(timezone.utc),
    )
    db.add(inv_row)
    db.flush()

    initial_state: InvestigationState = {
        "incident_id": incident_id,
        "investigation_id": investigation_id,
        "level": level,
        "actor": actor,
        "is_simulated": is_sim,
        "raw_signal": signal,
        "retry_count": 0,
        "max_retries": settings.MAX_AGENT_RETRIES,
        "tool_calls_count": 0,
        "tokens_used": 0,
        "agent_executions": [],
        "reasoning_trace": [],
        "audit_events": [],
        "errors": [],
    }

    compiled = build_investigation_graph(db, on_progress=on_progress)
    with trace_span("investigation.run", {"incident_id": incident_id, "investigation_id": investigation_id, "level": level}):
        final_state: InvestigationState = compiled.invoke(initial_state)

    elapsed_s = time.perf_counter() - t_start
    latency_ms = round(elapsed_s * 1000.0, 2)
    diagnosis = final_state.get("root_cause_diagnosis", {})
    confidence = final_state.get("confidence_assessment", {})
    anomaly = final_state.get("anomaly_assessment", {})
    val_status = (final_state.get("validation_result") or {}).get("status", "INCONCLUSIVE")

    # Update Incident metadata
    incident.failure_domain = final_state.get("failure_domain", "unknown_failure_class")
    incident.severity = final_state.get("severity", "MEDIUM")
    incident.status = (
        "FALSE_ALARM"
        if val_status == "FALSE_ALARM"
        else (
            "INCONCLUSIVE"
            if diagnosis.get("status") == "INCONCLUSIVE" and level == "LEVEL_01"
            else ("DIAGNOSED" if level == "LEVEL_01" else "PENDING_HUMAN_APPROVAL")
        )
    )
    dep_nodes = [n["id"] for n in (final_state.get("dependency_graph") or {}).get("nodes", [])]
    if dep_nodes:
        incident.affected_services = dep_nodes

    svc_row = db.query(MonitoredService).filter(MonitoredService.service_name == svc_name).first()
    if svc_row:
        svc_row.health_status = "DEGRADED" if final_state.get("is_genuine_incident") else "HEALTHY"

    # Persist Anomaly record
    db.add(
        Anomaly(
            anomaly_id=f"ANM-{uuid.uuid4().hex[:10].upper()}",
            service_name=svc_name,
            metric_name=str(final_state["normalized_signal"]["metric_name"]),
            observed_value=float(anomaly.get("observed_value", 0.0)),
            baseline_mean=float(anomaly.get("baseline_mean", 0.0)),
            z_score=float(anomaly.get("z_score", 0.0)),
            isolation_score=float(anomaly.get("isolation_score", 0.0)),
            is_genuine_incident=bool(final_state.get("is_genuine_incident", True)),
            severity=final_state.get("severity", "MEDIUM"),
            is_simulated=is_sim,
            details_json=anomaly,
        )
    )

    # Persist Agent Runs
    for step in final_state.get("agent_executions", []):
        db.add(
            AgentExecution(
                execution_id=f"EXE-{uuid.uuid4().hex[:10].upper()}",
                investigation_id=investigation_id,
                incident_id=incident_id,
                agent_name=step["agent_name"],
                step_order=step["step_order"],
                status=step["status"],
                duration_ms=step["duration_ms"],
                input_summary=step["input_summary"],
                output_summary=step["output_summary"],
                tokens_used=step["tokens_used"],
                metadata_json={"timestamp": step.get("timestamp")},
            )
        )

    # Persist Evidence Records (with SHA-256 hash, collection method, trust classification, embeddings)
    for ev in final_state.get("evidence_records", []):
        db.add(
            EvidenceRecord(
                evidence_id=f"{investigation_id}-{ev['evidence_id']}",
                short_id=ev["evidence_id"],
                incident_id=incident_id,
                investigation_id=investigation_id,
                source_type=ev["source_type"],
                source_name=ev["source_name"],
                timestamp=ev["timestamp"],
                retrieval_timestamp=ev["retrieval_timestamp"],
                collection_method=ev.get("collection_method", "read_only_tool"),
                reference_id=ev["reference_id"],
                content_hash=ev.get("content_hash", ""),
                trust_classification=ev.get("trust_classification", "UNTRUSTED_SIMULATED_TELEMETRY"),
                summary=ev["summary"],
                retrieved_content=ev.get("retrieved_content", ev["summary"]),
                relevance=ev["relevance"],
                integrity_status=ev["integrity_status"],
                raw_observation_json=ev.get("raw_observation", {}),
                embedding_json=ev.get("embedding", []),
                is_simulated=bool(ev.get("is_simulated", is_sim)),
            )
        )

    # Persist Hypotheses
    for hyp in final_state.get("hypotheses", []):
        db.add(
            RootCauseHypothesis(
                hypothesis_id=f"{investigation_id}-{hyp['hypothesis_id']}",
                incident_id=incident_id,
                investigation_id=investigation_id,
                title=hyp["title"],
                description=hyp["description"],
                failure_domain=hyp["failure_domain"],
                supporting_evidence_ids=hyp.get("supporting_evidence_ids", []),
                contradictory_evidence_ids=hyp.get("contradictory_evidence_ids", []),
                supporting_requirements=hyp.get("supporting_requirements", []),
                contradicting_requirements=hyp.get("contradicting_requirements", []),
                missing_evidence=hyp.get("missing_evidence", []),
                temporal_consistency=hyp.get("temporal_consistency", 0.0),
                dependency_consistency=hyp.get("dependency_consistency", 0.0),
                confidence_score=hyp.get("confidence_score", 0.0),
                evidence_status=hyp.get("evidence_status", "INSUFFICIENT_EVIDENCE"),
                status=hyp.get("status", "candidate"),
                rank=hyp.get("rank", 1),
            )
        )

    # Persist Timeline Events (Incident Time Machine)
    for tl in final_state.get("timeline_events", []):
        db.add(
            IncidentTimelineEvent(
                timeline_event_id=f"TL-{uuid.uuid4().hex[:10].upper()}",
                incident_id=incident_id,
                investigation_id=investigation_id,
                timestamp=tl.get("timestamp", ""),
                category=tl.get("category", "OBSERVATION"),
                evidence_id=tl.get("evidence_id", ""),
                reference_id=tl.get("reference_id", ""),
                service_name=tl.get("service_name", svc_name),
                summary=tl.get("summary", ""),
                causation_status=tl.get("causation_status", "OBSERVED_SYMPTOM"),
                relationship_note=tl.get("relationship", ""),
                confidence_note=tl.get("note", ""),
                metadata_json=tl,
            )
        )

    # Persist Confidence Assessment
    db.add(
        ConfidenceAssessment(
            assessment_id=f"CNF-{uuid.uuid4().hex[:10].upper()}",
            incident_id=incident_id,
            investigation_id=investigation_id,
            overall_score=confidence.get("overall_score", 0.0),
            classification=confidence.get("classification", "INCONCLUSIVE"),
            evidence_quality_score=confidence.get("evidence_quality_score", 0.0),
            source_reliability_score=confidence.get("source_reliability_score", 0.0),
            temporal_consistency_score=confidence.get("temporal_consistency_score", 0.0),
            metric_relationship_score=confidence.get("metric_relationship_score", 0.0),
            trace_relationship_score=confidence.get("trace_relationship_score", 0.0),
            dependency_consistency_score=confidence.get("dependency_consistency_score", 0.0),
            historical_consistency_score=confidence.get("historical_consistency_score", 0.0),
            contradiction_penalty=confidence.get("contradiction_penalty", 0.0),
            uncertainty_notes=confidence.get("uncertainty_notes", []),
            formula_version=confidence.get("formula_version", "confidence-calibrated-v2.0"),
        )
    )

    # Persist Diagnosis Report (Level 01 output)
    diag_md = (
        f"# Diagnosis Report — {incident_id}\n\n"
        f"- **Status:** {diagnosis.get('status')}\n"
        f"- **Domain:** {incident.failure_domain}\n"
        f"- **Severity:** {incident.severity}\n"
        f"- **Confidence:** {confidence.get('overall_score')} ({confidence.get('classification')})\n\n"
        f"## Probable Root Cause\n{diagnosis.get('probable_root_cause')}\n\n"
        f"## Causal Explanation\n{diagnosis.get('causal_explanation')}\n"
    )
    db.add(
        DiagnosisReport(
            report_id=f"REP-{uuid.uuid4().hex[:10].upper()}",
            incident_id=incident_id,
            investigation_id=investigation_id,
            probable_root_cause=diagnosis.get("probable_root_cause", "INCONCLUSIVE"),
            causal_chain=diagnosis.get("causal_chain", []),
            causal_explanation=diagnosis.get("causal_explanation", ""),
            status=diagnosis.get("status", "INCONCLUSIVE"),
            cited_evidence_ids=diagnosis.get("cited_evidence_ids", []),
            contradictory_evidence_ids=diagnosis.get("contradictory_evidence_ids", []),
            alternative_explanations=diagnosis.get("alternative_explanations", []),
            missing_information=diagnosis.get("missing_information", []),
            report_markdown=diag_md,
        )
    )

    # Persist inferred dependency edges if any
    for edge in (final_state.get("dependency_graph") or {}).get("edges", []):
        if edge.get("confidence_type") == "INFERRED":
            db.add(
                DependencyRelationship(
                    relationship_id=f"DEP-{uuid.uuid4().hex[:10].upper()}",
                    incident_id=incident_id,
                    upstream_service=edge["upstream_service"],
                    downstream_service=edge["downstream_service"],
                    relationship_type=edge.get("relationship_type", "trace_inferred_call"),
                    upstream_type=edge.get("upstream_type", "service"),
                    downstream_type=edge.get("downstream_type", "service"),
                    confidence_type="INFERRED",
                    evidence_id=edge.get("evidence_id"),
                    latency_impact_ms=edge.get("latency_impact_ms"),
                )
            )

    # Persist Level 02 normalized tables (recommendations, risks, impact, validation, rollback, approval_package)
    if level == "LEVEL_02" and final_state.get("remediation_advisory"):
        adv = final_state["remediation_advisory"]
        rec_meta = final_state.get("selected_recommendation") or {}
        rec_id = rec_meta.get("recommendation_id") or f"REC-{uuid.uuid4().hex[:10].upper()}"
        db.add(
            RemediationRecommendation(
                recommendation_id=rec_id,
                incident_id=incident_id,
                investigation_id=investigation_id,
                recommended_action=adv.get("recommended_action", ""),
                technical_explanation=adv.get("technical_explanation", ""),
                affected_components=adv.get("affected_components", []),
                preconditions=adv.get("preconditions", []),
                options_json=adv.get("remediation_options", []),
                missing_information=adv.get("missing_information", []),
                execution_permitted=False,
            )
        )
        db.flush()

        db.add(
            RiskAssessment(
                risk_id=f"RSK-{uuid.uuid4().hex[:10].upper()}",
                incident_id=incident_id,
                investigation_id=investigation_id,
                recommendation_id=rec_id,
                risk_severity=adv.get("risk_severity", "MEDIUM"),
                potential_risks=adv.get("potential_risks", []),
                mitigation_notes=adv.get("preconditions", []),
            )
        )
        db.add(
            ImpactAssessment(
                impact_id=f"IMP-{uuid.uuid4().hex[:10].upper()}",
                incident_id=incident_id,
                investigation_id=investigation_id,
                recommendation_id=rec_id,
                expected_impact=str(adv.get("expected_outcome", "")),
                business_impact=str(adv.get("business_impact", "")),
                technical_impact=str(adv.get("technical_explanation", "")),
                affected_components=adv.get("affected_components", []),
            )
        )
        db.add(
            ValidationPlan(
                validation_id=f"VAL-{uuid.uuid4().hex[:10].upper()}",
                incident_id=incident_id,
                investigation_id=investigation_id,
                recommendation_id=rec_id,
                validation_steps=adv.get("validation_plan", []),
                success_criteria=adv.get("success_criteria", []),
            )
        )
        db.add(
            RollbackPlan(
                rollback_id=f"RBK-{uuid.uuid4().hex[:10].upper()}",
                incident_id=incident_id,
                investigation_id=investigation_id,
                recommendation_id=rec_id,
                rollback_steps=adv.get("rollback_plan", []),
                rollback_triggers=adv.get("rollback_triggers", []),
            )
        )

    if level == "LEVEL_02" and final_state.get("approval_package_json"):
        pkg_json = final_state["approval_package_json"]
        db.add(
            ApprovalPackage(
                package_id=pkg_json["package_id"],
                incident_id=incident_id,
                investigation_id=investigation_id,
                version=pkg_json.get("package_version", 1),
                status=pkg_json.get("status", "PENDING_HUMAN_APPROVAL"),
                execution_permitted=False,
                package_json=pkg_json,
                report_markdown=final_state.get("approval_report_markdown", ""),
                model_identifier=settings.MODEL_IDENTIFIER,
                model_version=settings.MODEL_VERSION,
                prompt_version=settings.PROMPT_VERSION,
            )
        )

    # Finalize Investigation row with checkpoint & trace
    inv_row.status = "COMPLETED"
    inv_row.current_agent = final_state.get("current_agent", "Completed")
    inv_row.retry_count = final_state.get("retry_count", 0)
    inv_row.completed_at = datetime.now(timezone.utc)
    inv_row.latency_ms = latency_ms
    inv_row.tool_calls_count = final_state.get("tool_calls_count", 0)
    inv_row.token_usage_json = {
        "total_tokens": final_state.get("tokens_used", 0),
        "provider": settings.LLM_PROVIDER,
        "model": settings.MODEL_IDENTIFIER,
    }
    inv_row.state_checkpoint_json = {
        "timeline_events": final_state.get("timeline_events", []),
        "dependency_graph": final_state.get("dependency_graph", {}),
        "evidence_dna_graph": final_state.get("evidence_dna_graph", {}),
        "validation_result": final_state.get("validation_result", {}),
        "remediation_advisory": final_state.get("remediation_advisory", {}),
        "vector_retrieval_matches": final_state.get("vector_retrieval_matches", []),
    }
    inv_row.reasoning_trace_json = final_state.get("reasoning_trace", [])

    record_audit_event(
        db,
        actor=actor,
        action_type="INVESTIGATION_COMPLETED",
        resource_type="investigation",
        resource_id=incident_id,
        policy_check_passed=True,
        details={
            "incident_id": incident_id,
            "investigation_id": investigation_id,
            "level": level,
            "diagnosis_status": diagnosis.get("status"),
            "latency_ms": latency_ms,
        },
    )
    db.commit()

    INVESTIGATIONS_TOTAL.labels(
        level=level,
        failure_domain=incident.failure_domain,
        diagnosis_status=str(diagnosis.get("status", "INCONCLUSIVE")),
    ).inc()
    INVESTIGATION_DURATION_SECONDS.labels(level=level).observe(elapsed_s)

    return {
        "incident_id": incident_id,
        "investigation_id": investigation_id,
        "signal_id": signal_id,
        "level": level,
        "status": "COMPLETED",
        "latency_ms": latency_ms,
        "is_genuine_incident": final_state.get("is_genuine_incident"),
        "failure_domain": incident.failure_domain,
        "severity": incident.severity,
        "diagnosis": diagnosis,
        "confidence": confidence,
        "validation": final_state.get("validation_result"),
        "evidence_records": final_state.get("evidence_records", []),
        "evidence_dna_graph": final_state.get("evidence_dna_graph", {}),
        "hypotheses": final_state.get("hypotheses", []),
        "timeline_events": final_state.get("timeline_events", []),
        "dependency_graph": final_state.get("dependency_graph", {}),
        "remediation_advisory": final_state.get("remediation_advisory"),
        "approval_package_json": final_state.get("approval_package_json"),
        "approval_report_markdown": final_state.get("approval_report_markdown"),
        "agent_executions": final_state.get("agent_executions", []),
        "reasoning_trace": final_state.get("reasoning_trace", []),
        "tool_calls_count": final_state.get("tool_calls_count", 0),
        "tokens_used": final_state.get("tokens_used", 0),
    }
