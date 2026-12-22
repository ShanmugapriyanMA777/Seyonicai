"""Validated REST API router for SEYONEX AI (Section 13)."""

from datetime import datetime, timezone
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.api.ws import ws_manager
from backend.config import get_settings
from backend.database.models import (
    AgentExecution,
    Anomaly,
    ApprovalDecision,
    ApprovalPackage,
    AuditLog,
    ConfidenceAssessment,
    DataSource,
    DependencyRelationship,
    DiagnosisReport,
    EvaluationRun,
    EvidenceRecord,
    Incident,
    Investigation,
    ModelRegistry,
    MonitoredService,
    RootCauseHypothesis,
    TelemetryEvent,
)
from backend.database.session import get_db
from backend.investigation.tool_registry import tool_registry
from backend.models.schemas import ApprovalDecisionRequest, InvestigateSignalRequest
from backend.orchestration.graph import run_autonomous_investigation
from backend.security.audit import record_audit_event
from backend.security.guardrails import ReadOnlyPolicyError, get_readonly_policy_status
from backend.security.rbac import authorize_action
from telemetry_simulator.generator import (
    STANDARD_SCENARIOS,
    UNSEEN_EVALUATION_SCENARIOS,
    materialize_scenario_telemetry,
)

router = APIRouter(prefix="/api", tags=["SEYONEX AI"])
settings = get_settings()


@router.get("/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "HEALTHY",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "read_only_mode": True,
        "allow_remediation_execution": False,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/dashboard/overview")
def get_dashboard_overview(db: Session = Depends(get_db)) -> Dict[str, Any]:
    incidents = db.query(Incident).order_by(Incident.detected_at.desc()).all()
    anomalies = db.query(Anomaly).order_by(Anomaly.detected_at.desc()).all()
    investigations = db.query(Investigation).order_by(Investigation.started_at.desc()).all()
    packages = db.query(ApprovalPackage).order_by(ApprovalPackage.created_at.desc()).all()
    services = db.query(MonitoredService).all()
    evidence_count = db.query(EvidenceRecord).count()
    audit_count = db.query(AuditLog).count()
    confidences = db.query(ConfidenceAssessment).all()

    avg_confidence = (
        round(sum(c.overall_score for c in confidences) / len(confidences), 4)
        if confidences
        else 0.0
    )

    severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for inc in incidents:
        severity_counts[inc.severity] = severity_counts.get(inc.severity, 0) + 1

    domain_counts: Dict[str, int] = {}
    for inc in incidents:
        domain_counts[inc.failure_domain] = domain_counts.get(inc.failure_domain, 0) + 1

    return {
        "summary": {
            "total_incidents": len(incidents),
            "active_incidents": sum(1 for i in incidents if i.status in {"OPEN", "INVESTIGATING", "DIAGNOSED", "AWAITING_APPROVAL"}),
            "false_alarms_filtered": sum(1 for a in anomalies if not a.is_genuine_incident),
            "total_anomalies": len(anomalies),
            "total_investigations": len(investigations),
            "evidence_records_collected": evidence_count,
            "monitored_services": len(services),
            "pending_approvals": sum(1 for p in packages if p.status == "PENDING_APPROVAL"),
            "average_confidence": avg_confidence,
            "audit_events_recorded": audit_count,
        },
        "severity_breakdown": severity_counts,
        "domain_breakdown": domain_counts,
        "security_posture": get_readonly_policy_status(),
        "recent_incidents": [
            {
                "incident_id": i.incident_id,
                "title": i.title,
                "failure_domain": i.failure_domain,
                "severity": i.severity,
                "status": i.status,
                "affected_services": i.affected_services,
                "is_simulated": i.is_simulated,
                "detected_at": i.detected_at.isoformat() if i.detected_at else "",
            }
            for i in incidents[:8]
        ],
        "approval_queue": [
            {
                "package_id": p.package_id,
                "incident_id": p.incident_id,
                "status": p.status,
                "version": p.version,
                "created_at": p.created_at.isoformat() if p.created_at else "",
            }
            for p in packages[:6]
        ],
    }


@router.get("/monitoring/live")
def get_live_monitoring(
    service_name: Optional[str] = Query(default=None),
    limit: int = Query(default=80, ge=10, le=300),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    services = db.query(MonitoredService).order_by(MonitoredService.service_name.asc()).all()
    q = db.query(TelemetryEvent)
    if service_name:
        q = q.filter(TelemetryEvent.service_name == service_name)
    events = q.order_by(TelemetryEvent.timestamp.desc()).limit(limit).all()

    metric_points = []
    recent_logs = []
    for ev in reversed(events):
        payload = ev.payload_json or {}
        if ev.event_type == "metric":
            metric_points.append({
                "timestamp": ev.timestamp.isoformat() if ev.timestamp else "",
                "service_name": ev.service_name,
                "metric_name": payload.get("metric_name", "metric"),
                "value": payload.get("value", 0),
                "baseline_mean": payload.get("baseline_mean", 0),
                "severity": ev.severity,
                "is_simulated": ev.is_simulated,
            })
        elif ev.event_type in {"log", "config_change", "deployment"}:
            recent_logs.append({
                "event_id": ev.event_id,
                "timestamp": ev.timestamp.isoformat() if ev.timestamp else "",
                "service_name": ev.service_name,
                "event_type": ev.event_type,
                "severity": ev.severity,
                "message": payload.get("message") or payload.get("summary") or str(payload),
                "is_simulated": ev.is_simulated,
            })

    return {
        "data_origin_notice": "Simulated streams are explicitly labeled [SIMULATED]; real connectors require read-only endpoint configuration.",
        "services": [
            {
                "service_name": s.service_name,
                "domain": s.domain,
                "tier": s.tier,
                "health_status": s.health_status,
                "is_simulated": s.is_simulated,
            }
            for s in services
        ],
        "metric_series": metric_points[-60:],
        "recent_events": list(reversed(recent_logs[-25:])),
    }


@router.get("/anomalies")
def get_anomalies(db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(Anomaly).order_by(Anomaly.detected_at.desc()).limit(100).all()
    return {
        "anomalies": [
            {
                "anomaly_id": a.anomaly_id,
                "service_name": a.service_name,
                "metric_name": a.metric_name,
                "observed_value": a.observed_value,
                "baseline_mean": a.baseline_mean,
                "z_score": a.z_score,
                "isolation_score": a.isolation_score,
                "is_genuine_incident": a.is_genuine_incident,
                "severity": a.severity,
                "detected_at": a.detected_at.isoformat() if a.detected_at else "",
                "is_simulated": a.is_simulated,
                "details": a.details_json,
            }
            for a in rows
        ]
    }


@router.get("/incidents")
def list_incidents(db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(Incident).order_by(Incident.detected_at.desc()).all()
    result = []
    for inc in rows:
        latest_conf = (
            db.query(ConfidenceAssessment)
            .filter(ConfidenceAssessment.incident_id == inc.incident_id)
            .order_by(ConfidenceAssessment.created_at.desc())
            .first()
        )
        latest_diag = (
            db.query(DiagnosisReport)
            .filter(DiagnosisReport.incident_id == inc.incident_id)
            .order_by(DiagnosisReport.created_at.desc())
            .first()
        )
        result.append({
            "incident_id": inc.incident_id,
            "title": inc.title,
            "summary": inc.summary,
            "signal_source": inc.signal_source,
            "affected_services": inc.affected_services,
            "failure_domain": inc.failure_domain,
            "severity": inc.severity,
            "status": inc.status,
            "is_simulated": inc.is_simulated,
            "detected_at": inc.detected_at.isoformat() if inc.detected_at else "",
            "confidence_score": latest_conf.overall_score if latest_conf else None,
            "confidence_label": latest_conf.classification if latest_conf else None,
            "diagnosis_status": latest_diag.status if latest_diag else None,
        })
    return {"incidents": result}


@router.get("/incidents/{incident_id}")
def get_incident_detail(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    inc = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")

    invs = (
        db.query(Investigation)
        .filter(Investigation.incident_id == incident_id)
        .order_by(Investigation.version.desc())
        .all()
    )
    latest_inv = invs[0] if invs else None
    evidence = db.query(EvidenceRecord).filter(EvidenceRecord.incident_id == incident_id).all()
    hypotheses = (
        db.query(RootCauseHypothesis)
        .filter(RootCauseHypothesis.incident_id == incident_id)
        .order_by(RootCauseHypothesis.rank.asc())
        .all()
    )
    diag = (
        db.query(DiagnosisReport)
        .filter(DiagnosisReport.incident_id == incident_id)
        .order_by(DiagnosisReport.created_at.desc())
        .first()
    )
    conf = (
        db.query(ConfidenceAssessment)
        .filter(ConfidenceAssessment.incident_id == incident_id)
        .order_by(ConfidenceAssessment.created_at.desc())
        .first()
    )
    pkg = (
        db.query(ApprovalPackage)
        .filter(ApprovalPackage.incident_id == incident_id)
        .order_by(ApprovalPackage.created_at.desc())
        .first()
    )

    return {
        "incident": {
            "incident_id": inc.incident_id,
            "title": inc.title,
            "summary": inc.summary,
            "signal_source": inc.signal_source,
            "affected_services": inc.affected_services,
            "failure_domain": inc.failure_domain,
            "severity": inc.severity,
            "status": inc.status,
            "is_simulated": inc.is_simulated,
            "detected_at": inc.detected_at.isoformat() if inc.detected_at else "",
            "raw_signal": inc.raw_signal_json,
        },
        "latest_investigation": {
            "investigation_id": latest_inv.investigation_id,
            "version": latest_inv.version,
            "level": latest_inv.level,
            "status": latest_inv.status,
            "latency_ms": latest_inv.latency_ms,
            "tool_calls_count": latest_inv.tool_calls_count,
            "token_usage": latest_inv.token_usage_json,
            "timeline_events": (latest_inv.state_checkpoint_json or {}).get("timeline_events", []),
            "dependency_graph": (latest_inv.state_checkpoint_json or {}).get("dependency_graph", {}),
            "validation_result": (latest_inv.state_checkpoint_json or {}).get("validation_result", {}),
            "remediation_advisory": (latest_inv.state_checkpoint_json or {}).get("remediation_advisory", {}),
            "reasoning_trace": latest_inv.reasoning_trace_json,
        }
        if latest_inv
        else None,
        "evidence": [
            {
                "evidence_id": e.evidence_id.split("-")[-1] if "-" in e.evidence_id else e.evidence_id,
                "full_evidence_id": e.evidence_id,
                "source_type": e.source_type,
                "source_name": e.source_name,
                "timestamp": e.timestamp,
                "retrieval_timestamp": e.retrieval_timestamp,
                "reference_id": e.reference_id,
                "summary": e.summary,
                "relevance": e.relevance,
                "integrity_status": e.integrity_status,
                "is_simulated": e.is_simulated,
            }
            for e in evidence
        ],
        "hypotheses": [
            {
                "hypothesis_id": h.hypothesis_id,
                "title": h.title,
                "description": h.description,
                "failure_domain": h.failure_domain,
                "supporting_evidence_ids": h.supporting_evidence_ids,
                "contradictory_evidence_ids": h.contradictory_evidence_ids,
                "missing_evidence": h.missing_evidence,
                "temporal_consistency": h.temporal_consistency,
                "dependency_consistency": h.dependency_consistency,
                "confidence_score": h.confidence_score,
                "status": h.status,
                "rank": h.rank,
            }
            for h in hypotheses
        ],
        "diagnosis": {
            "report_id": diag.report_id,
            "probable_root_cause": diag.probable_root_cause,
            "causal_explanation": diag.causal_explanation,
            "status": diag.status,
            "cited_evidence_ids": diag.cited_evidence_ids,
            "alternative_explanations": diag.alternative_explanations,
            "missing_information": diag.missing_information,
            "report_markdown": diag.report_markdown,
        }
        if diag
        else None,
        "confidence": {
            "overall_score": conf.overall_score,
            "classification": conf.classification,
            "evidence_quality_score": conf.evidence_quality_score,
            "source_reliability_score": conf.source_reliability_score,
            "temporal_consistency_score": conf.temporal_consistency_score,
            "metric_relationship_score": conf.metric_relationship_score,
            "trace_relationship_score": conf.trace_relationship_score,
            "dependency_consistency_score": conf.dependency_consistency_score,
            "historical_consistency_score": conf.historical_consistency_score,
            "contradiction_penalty": conf.contradiction_penalty,
            "uncertainty_notes": conf.uncertainty_notes,
            "formula_version": conf.formula_version,
        }
        if conf
        else None,
        "approval_package": {
            "package_id": pkg.package_id,
            "status": pkg.status,
            "version": pkg.version,
            "package_json": pkg.package_json,
            "report_markdown": pkg.report_markdown,
        }
        if pkg
        else None,
    }


@router.post("/incidents/investigate")
def trigger_investigation(req: InvestigateSignalRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        authorize_action(req.role, "trigger:investigation")
    except ReadOnlyPolicyError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    all_scenarios = {s.scenario_key: s for s in STANDARD_SCENARIOS + UNSEEN_EVALUATION_SCENARIOS}

    if req.scenario_key:
        if req.scenario_key not in all_scenarios:
            raise HTTPException(status_code=404, detail=f"Scenario '{req.scenario_key}' not found")
        signal = materialize_scenario_telemetry(db, all_scenarios[req.scenario_key])
    else:
        svc = req.service_name or "custom-workload-svc"
        metric = req.metric_name or "error_rate_pct"
        val = req.observed_value if req.observed_value is not None else 45.0
        signal = {
            "signal_id": f"SIG-{uuid.uuid4().hex[:10].upper()}",
            "title": req.title or f"Inbound Signal on {svc} ({metric})",
            "service_name": svc,
            "metric_name": metric,
            "observed_value": val,
            "baseline_mean": req.baseline_mean if req.baseline_mean is not None else 1.0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source": "API Signal Ingestion [CUSTOM]",
            "is_simulated": True,
            "raw_message": req.raw_message or f"Anomalous {metric}={val} reported on {svc}",
        }
        # Persist inbound custom telemetry point so read-only tools observe it
        db.add(
            TelemetryEvent(
                event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                service_name=svc,
                event_type="metric",
                severity="CRITICAL",
                timestamp=datetime.now(timezone.utc),
                is_simulated=True,
                payload_json={"metric_name": metric, "value": val, "baseline_mean": signal["baseline_mean"]},
            )
        )
        if req.raw_message:
            db.add(
                TelemetryEvent(
                    event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                    service_name=svc,
                    event_type="log",
                    severity="ERROR",
                    timestamp=datetime.now(timezone.utc),
                    is_simulated=True,
                    payload_json={"error_code": "SIGNAL_LOG", "message": req.raw_message},
                )
            )
        db.flush()

    result = run_autonomous_investigation(
        db,
        signal=signal,
        level=req.level,
        actor=req.actor,
        on_progress=ws_manager.broadcast_sync,
    )
    ws_manager.broadcast_sync({
        "type": "investigation_completed",
        "incident_id": result["incident_id"],
        "investigation_id": result["investigation_id"],
        "severity": result["severity"],
        "failure_domain": result["failure_domain"],
    })
    return result


@router.get("/investigations")
def list_investigations(db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(Investigation).order_by(Investigation.started_at.desc()).all()
    return {
        "investigations": [
            {
                "investigation_id": r.investigation_id,
                "incident_id": r.incident_id,
                "version": r.version,
                "level": r.level,
                "status": r.status,
                "current_agent": r.current_agent,
                "retry_count": r.retry_count,
                "latency_ms": r.latency_ms,
                "tool_calls_count": r.tool_calls_count,
                "token_usage": r.token_usage_json,
                "started_at": r.started_at.isoformat() if r.started_at else "",
                "completed_at": r.completed_at.isoformat() if r.completed_at else "",
            }
            for r in rows
        ]
    }


@router.get("/investigations/{investigation_id}")
def get_investigation(investigation_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    inv = db.query(Investigation).filter(Investigation.investigation_id == investigation_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    execs = (
        db.query(AgentExecution)
        .filter(AgentExecution.investigation_id == investigation_id)
        .order_by(AgentExecution.step_order.asc())
        .all()
    )
    return {
        "investigation_id": inv.investigation_id,
        "incident_id": inv.incident_id,
        "version": inv.version,
        "level": inv.level,
        "status": inv.status,
        "latency_ms": inv.latency_ms,
        "tool_calls_count": inv.tool_calls_count,
        "token_usage": inv.token_usage_json,
        "checkpoint": inv.state_checkpoint_json,
        "reasoning_trace": inv.reasoning_trace_json,
        "agent_executions": [
            {
                "execution_id": e.execution_id,
                "agent_name": e.agent_name,
                "step_order": e.step_order,
                "status": e.status,
                "duration_ms": e.duration_ms,
                "input_summary": e.input_summary,
                "output_summary": e.output_summary,
                "tokens_used": e.tokens_used,
            }
            for e in execs
        ],
    }


@router.get("/evidence/{incident_id}")
def get_evidence_for_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(EvidenceRecord).filter(EvidenceRecord.incident_id == incident_id).all()
    return {
        "incident_id": incident_id,
        "evidence": [
            {
                "evidence_id": e.evidence_id.split("-")[-1] if "-" in e.evidence_id else e.evidence_id,
                "full_evidence_id": e.evidence_id,
                "incident_id": e.incident_id,
                "source_type": e.source_type,
                "source_name": e.source_name,
                "timestamp": e.timestamp,
                "retrieval_timestamp": e.retrieval_timestamp,
                "reference_id": e.reference_id,
                "summary": e.summary,
                "relevance": e.relevance,
                "integrity_status": e.integrity_status,
                "is_simulated": e.is_simulated,
            }
            for e in rows
        ],
    }


@router.get("/root-cause/{incident_id}")
def get_root_cause_for_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    diag = (
        db.query(DiagnosisReport)
        .filter(DiagnosisReport.incident_id == incident_id)
        .order_by(DiagnosisReport.created_at.desc())
        .first()
    )
    if not diag:
        raise HTTPException(status_code=404, detail="Diagnosis not found for incident")
    conf = (
        db.query(ConfidenceAssessment)
        .filter(ConfidenceAssessment.incident_id == incident_id)
        .order_by(ConfidenceAssessment.created_at.desc())
        .first()
    )
    hyps = (
        db.query(RootCauseHypothesis)
        .filter(RootCauseHypothesis.incident_id == incident_id)
        .order_by(RootCauseHypothesis.rank.asc())
        .all()
    )
    return {
        "incident_id": incident_id,
        "diagnosis": {
            "report_id": diag.report_id,
            "status": diag.status,
            "probable_root_cause": diag.probable_root_cause,
            "causal_explanation": diag.causal_explanation,
            "cited_evidence_ids": diag.cited_evidence_ids,
            "alternative_explanations": diag.alternative_explanations,
            "missing_information": diag.missing_information,
        },
        "confidence": {
            "overall_score": conf.overall_score if conf else 0.0,
            "classification": conf.classification if conf else "INCONCLUSIVE",
            "uncertainty_notes": conf.uncertainty_notes if conf else [],
        },
        "hypotheses": [
            {
                "hypothesis_id": h.hypothesis_id,
                "title": h.title,
                "confidence_score": h.confidence_score,
                "status": h.status,
                "rank": h.rank,
                "supporting_evidence_ids": h.supporting_evidence_ids,
                "contradictory_evidence_ids": h.contradictory_evidence_ids,
            }
            for h in hyps
        ],
    }


@router.get("/dependencies")
def get_dependencies(incident_id: Optional[str] = Query(default=None), db: Session = Depends(get_db)) -> Dict[str, Any]:
    q = db.query(DependencyRelationship)
    if incident_id:
        q = q.filter(DependencyRelationship.incident_id == incident_id)
    rows = q.all()
    services = db.query(MonitoredService).all()
    return {
        "nodes": [
            {
                "service_name": s.service_name,
                "domain": s.domain,
                "health_status": s.health_status,
                "is_simulated": s.is_simulated,
            }
            for s in services
        ],
        "edges": [
            {
                "relationship_id": r.relationship_id,
                "incident_id": r.incident_id,
                "upstream_service": r.upstream_service,
                "downstream_service": r.downstream_service,
                "relationship_type": r.relationship_type,
                "confidence_type": r.confidence_type,
                "evidence_id": r.evidence_id,
                "latency_impact_ms": r.latency_impact_ms,
            }
            for r in rows
        ],
    }


@router.get("/agents/status")
def get_agents_status(db: Session = Depends(get_db)) -> Dict[str, Any]:
    execs = db.query(AgentExecution).order_by(AgentExecution.started_at.desc()).limit(100).all()
    agents_summary: Dict[str, Dict[str, Any]] = {}
    for e in execs:
        if e.agent_name not in agents_summary:
            agents_summary[e.agent_name] = {
                "agent_name": e.agent_name,
                "step_order": e.step_order,
                "last_status": e.status,
                "last_duration_ms": e.duration_ms,
                "last_output": e.output_summary,
                "total_runs": 1,
                "total_tokens": e.tokens_used,
            }
        else:
            agents_summary[e.agent_name]["total_runs"] += 1
            agents_summary[e.agent_name]["total_tokens"] += e.tokens_used

    return {
        "orchestrator": "LangGraph StateGraph (Typed InvestigationState)",
        "agents": sorted(agents_summary.values(), key=lambda x: x["step_order"]),
        "recent_executions": [
            {
                "execution_id": e.execution_id,
                "investigation_id": e.investigation_id,
                "agent_name": e.agent_name,
                "step_order": e.step_order,
                "status": e.status,
                "duration_ms": e.duration_ms,
                "input_summary": e.input_summary,
                "output_summary": e.output_summary,
                "tokens_used": e.tokens_used,
            }
            for e in execs[:30]
        ],
    }


@router.get("/reports")
def list_reports(db: Session = Depends(get_db)) -> Dict[str, Any]:
    diags = db.query(DiagnosisReport).order_by(DiagnosisReport.created_at.desc()).all()
    pkgs = db.query(ApprovalPackage).order_by(ApprovalPackage.created_at.desc()).all()
    pkg_by_inv = {p.investigation_id: p for p in pkgs}
    return {
        "reports": [
            {
                "report_id": d.report_id,
                "incident_id": d.incident_id,
                "investigation_id": d.investigation_id,
                "status": d.status,
                "probable_root_cause": d.probable_root_cause,
                "diagnosis_markdown": d.report_markdown,
                "approval_package_id": pkg_by_inv[d.investigation_id].package_id if d.investigation_id in pkg_by_inv else None,
                "approval_status": pkg_by_inv[d.investigation_id].status if d.investigation_id in pkg_by_inv else None,
                "approval_markdown": pkg_by_inv[d.investigation_id].report_markdown if d.investigation_id in pkg_by_inv else None,
                "approval_json": pkg_by_inv[d.investigation_id].package_json if d.investigation_id in pkg_by_inv else None,
                "created_at": d.created_at.isoformat() if d.created_at else "",
            }
            for d in diags
        ]
    }


@router.get("/security/audit")
def get_security_audit(db: Session = Depends(get_db)) -> Dict[str, Any]:
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(100).all()
    return {
        "audit_logs": [
            {
                "audit_id": l.audit_id,
                "actor": l.actor,
                "action_type": l.action_type,
                "resource_type": l.resource_type,
                "resource_id": l.resource_id,
                "access_mode": l.access_mode,
                "tool_name": l.tool_name,
                "policy_check_passed": l.policy_check_passed,
                "details": l.details_json,
                "timestamp": l.timestamp.isoformat() if l.timestamp else "",
            }
            for l in logs
        ]
    }


@router.get("/security/readonly-status")
def get_security_readonly_status(db: Session = Depends(get_db)) -> Dict[str, Any]:
    models = db.query(ModelRegistry).all()
    executed_count = db.query(ApprovalDecision).filter(ApprovalDecision.executed_remediation == True).count()  # noqa: E712
    return {
        **get_readonly_policy_status(),
        "remediation_executions_count": executed_count,
        "tools_registered": tool_registry.list_tools(),
        "models_registered": [
            {
                "model_id": m.model_id,
                "provider": m.provider,
                "model_version": m.model_version,
                "prompt_version": m.prompt_version,
            }
            for m in models
        ],
    }


@router.get("/approvals")
def list_approval_packages(db: Session = Depends(get_db)) -> Dict[str, Any]:
    pkgs = db.query(ApprovalPackage).order_by(ApprovalPackage.created_at.desc()).all()
    decisions = db.query(ApprovalDecision).order_by(ApprovalDecision.decided_at.desc()).all()
    dec_by_pkg: Dict[str, List[Dict[str, Any]]] = {}
    for d in decisions:
        dec_by_pkg.setdefault(d.package_id, []).append({
            "decision_id": d.decision_id,
            "engineer_id": d.engineer_id,
            "decision": d.decision,
            "comments": d.comments,
            "package_version": d.package_version,
            "executed_remediation": d.executed_remediation,
            "decided_at": d.decided_at.isoformat() if d.decided_at else "",
        })
    return {
        "packages": [
            {
                "package_id": p.package_id,
                "incident_id": p.incident_id,
                "investigation_id": p.investigation_id,
                "version": p.version,
                "status": p.status,
                "package_json": p.package_json,
                "report_markdown": p.report_markdown,
                "decisions": dec_by_pkg.get(p.package_id, []),
                "created_at": p.created_at.isoformat() if p.created_at else "",
            }
            for p in pkgs
        ]
    }


@router.post("/approval/{package_id}/decision")
def record_approval_decision(
    package_id: str,
    req: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Record a human approval decision. NEVER executes operational remediation."""
    try:
        authorize_action(req.role, "record:approval_decision")
    except ReadOnlyPolicyError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    pkg = db.query(ApprovalPackage).filter(ApprovalPackage.package_id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=404, detail=f"Approval package {package_id} not found")

    status_map = {
        "APPROVE": "APPROVED",
        "REJECT": "REJECTED",
        "REQUEST_MORE_INVESTIGATION": "MORE_INVESTIGATION_REQUESTED",
    }
    pkg.status = status_map[req.decision]

    inc = db.query(Incident).filter(Incident.incident_id == pkg.incident_id).first()
    if inc:
        inc.status = f"DECISION_{pkg.status}"

    decision_row = ApprovalDecision(
        decision_id=f"DEC-{uuid.uuid4().hex[:10].upper()}",
        package_id=pkg.package_id,
        incident_id=pkg.incident_id,
        engineer_id=req.engineer_id,
        decision=req.decision,
        comments=req.comments,
        package_version=pkg.version,
        executed_remediation=False,  # Strictly non-executable!
    )
    db.add(decision_row)

    record_audit_event(
        db,
        actor=req.engineer_id,
        action_type="HUMAN_APPROVAL_DECISION_RECORDED",
        resource_type="approval_package",
        resource_id=pkg.package_id,
        policy_check_passed=True,
        details={
            "decision": req.decision,
            "executed_remediation": False,
            "advisory_only": True,
        },
    )
    db.commit()

    ws_manager.broadcast_sync({
        "type": "approval_decision_recorded",
        "package_id": pkg.package_id,
        "incident_id": pkg.incident_id,
        "decision": req.decision,
        "executed_remediation": False,
    })

    return {
        "decision_id": decision_row.decision_id,
        "package_id": pkg.package_id,
        "incident_id": pkg.incident_id,
        "engineer_id": req.engineer_id,
        "decision": req.decision,
        "package_status": pkg.status,
        "comments": req.comments,
        "package_version": pkg.version,
        "executed_remediation": False,
        "advisory_notice": "Decision recorded in audit log. No operational remediation was executed.",
        "decided_at": decision_row.decided_at.isoformat(),
    }


@router.get("/scenarios")
def list_available_scenarios() -> Dict[str, Any]:
    return {
        "standard_scenarios": [
            {
                "scenario_key": s.scenario_key,
                "title": s.title,
                "primary_service": s.primary_service,
                "metric_name": s.metric_name,
                "severity": s.severity,
                "is_unseen_eval": s.is_unseen_eval,
            }
            for s in STANDARD_SCENARIOS
        ],
        "unseen_scenarios": [
            {
                "scenario_key": s.scenario_key,
                "title": s.title,
                "primary_service": s.primary_service,
                "metric_name": s.metric_name,
                "severity": s.severity,
                "is_unseen_eval": s.is_unseen_eval,
            }
            for s in UNSEEN_EVALUATION_SCENARIOS
        ],
    }


@router.get("/data-sources")
def list_data_sources(db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(DataSource).all()
    return {
        "data_sources": [
            {
                "id": d.id,
                "name": d.name,
                "source_type": d.source_type,
                "mode": d.mode,
                "endpoint_masked": d.endpoint_masked,
                "is_read_only": d.is_read_only,
                "status": d.status,
                "retention_days": d.retention_days,
                "last_synced_at": d.last_synced_at.isoformat() if d.last_synced_at else "",
            }
            for d in rows
        ]
    }


@router.get("/tools")
def list_investigation_tools() -> Dict[str, Any]:
    return {"tools": tool_registry.list_tools()}


@router.get("/evaluation/runs")
def list_evaluation_runs(db: Session = Depends(get_db)) -> Dict[str, Any]:
    runs = db.query(EvaluationRun).order_by(EvaluationRun.executed_at.desc()).limit(20).all()
    return {
        "runs": [
            {
                "run_id": r.run_id,
                "dataset_name": r.dataset_name,
                "total_scenarios": r.total_scenarios,
                "precision": r.precision,
                "recall": r.recall,
                "false_positive_rate": r.false_positive_rate,
                "root_cause_accuracy": r.root_cause_accuracy,
                "citation_correctness": r.citation_correctness,
                "unsupported_claim_rate": r.unsupported_claim_rate,
                "completeness_score": r.completeness_score,
                "confidence_calibration_error": r.confidence_calibration_error,
                "avg_latency_ms": r.avg_latency_ms,
                "total_tokens": r.total_tokens,
                "total_tool_calls": r.total_tool_calls,
                "security_violations": r.security_violations,
                "executed_at": r.executed_at.isoformat() if r.executed_at else "",
            }
            for r in runs
        ]
    }
