"""Validated REST API router for SEYONEX AI (/api and /api/v1)."""

from datetime import datetime, timezone
import json
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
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
    ImpactAssessment,
    Incident,
    IncidentTimelineEvent,
    Investigation,
    ModelRegistry,
    MonitoredService,
    RemediationRecommendation,
    RiskAssessment,
    RollbackPlan,
    RootCauseHypothesis,
    Signal,
    TelemetryEvent,
    ToolCallRecord,
    ValidationPlan,
)
from backend.database.session import check_db_health, get_db
from backend.governance.exporter import render_approval_package_pdf
from backend.intelligence.observability_telemetry import (
    APPROVAL_DECISIONS_TOTAL,
    SECURITY_BLOCKS_TOTAL,
    get_recent_otel_spans,
)
from backend.investigation.tool_registry import tool_registry
from backend.models.schemas import (
    ApprovalDecisionRequest,
    IncidentCreateRequest,
    InvestigateIncidentRequest,
    InvestigateSignalRequest,
    SignalCreateRequest,
)
from backend.orchestration.graph import run_autonomous_investigation
from backend.security.audit import record_audit_event
from backend.security.guardrails import ReadOnlyPolicyError, get_readonly_policy_status
from backend.security.rbac import authorize_action
from backend.security.sanitizer import sanitize_untrusted_payload
from telemetry_simulator.generator import (
    STANDARD_SCENARIOS,
    UNSEEN_EVALUATION_SCENARIOS,
    materialize_scenario_telemetry,
)

router = APIRouter(tags=["SEYONEX AI"])
settings = get_settings()


def _parse_ts(ts_str: Optional[str]) -> datetime:
    if not ts_str:
        return datetime.now(timezone.utc)
    try:
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


def _persist_custom_signal(db: Session, req: SignalCreateRequest) -> Signal:
    sanitized_msg, injections = sanitize_untrusted_payload(req.raw_message)
    sig_id = f"SIG-{uuid.uuid4().hex[:10].upper()}"
    ts = _parse_ts(req.timestamp)
    baseline = req.baseline_mean if req.baseline_mean is not None else 1.0
    title = req.title or f"Inbound Signal on {req.service_name} ({req.metric_name})"

    payload = {
        "signal_id": sig_id,
        "title": title,
        "service_name": req.service_name,
        "metric_name": req.metric_name,
        "observed_value": req.observed_value,
        "baseline_mean": baseline,
        "timestamp": ts.isoformat(),
        "source": req.source,
        "affected_services": req.affected_services or [req.service_name],
        "is_simulated": req.is_simulated,
        "raw_message": sanitized_msg,
    }

    sig_row = Signal(
        signal_id=sig_id,
        title=title,
        source=req.source,
        service_name=req.service_name,
        metric_name=req.metric_name,
        observed_value=req.observed_value,
        baseline_mean=baseline,
        signal_timestamp=ts,
        raw_message=str(sanitized_msg),
        normalized_payload=payload,
        is_simulated=req.is_simulated,
    )
    db.add(sig_row)

    # Record baseline & observed telemetry events so ML detector + Evidence Investigator observe them
    db.add(
        TelemetryEvent(
            event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
            service_name=req.service_name,
            event_type="metric",
            severity="CRITICAL" if abs(req.observed_value - baseline) > max(abs(baseline) * 0.5, 3.0) else "WARN",
            timestamp=ts,
            is_simulated=req.is_simulated,
            payload_json={"metric_name": req.metric_name, "value": req.observed_value, "baseline_mean": baseline},
        )
    )
    if sanitized_msg:
        db.add(
            TelemetryEvent(
                event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                service_name=req.service_name,
                event_type="log",
                severity="ERROR",
                timestamp=ts,
                is_simulated=req.is_simulated,
                payload_json={
                    "error_code": "SIGNAL_LOG",
                    "message": str(sanitized_msg),
                    "prompt_injections_neutralized": injections,
                },
            )
        )
    record_audit_event(
        db,
        actor=req.actor,
        action_type="SIGNAL_INGESTED",
        resource_type="signal",
        resource_id=sig_id,
        policy_check_passed=True,
        details={"service_name": req.service_name, "injections_neutralized": injections},
    )
    db.commit()
    return sig_row


# ---------------------------------------------------------------------------
# Health & Settings
# ---------------------------------------------------------------------------

@router.get("/api/health")
@router.get("/api/v1/health")
def health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    db_health = check_db_health(db)
    return {
        "status": "HEALTHY" if db_health["status"] == "HEALTHY" else "DEGRADED",
        "app": settings.APP_NAME,
        "subtitle": settings.APP_SUBTITLE,
        "tagline": settings.APP_TAGLINE,
        "version": settings.APP_VERSION,
        "team": settings.TEAM_NAME,
        "members": settings.TEAM_MEMBERS,
        "read_only_mode": True,
        "allow_remediation_execution": False,
        "database": db_health,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/api/settings")
@router.get("/api/v1/settings")
def get_system_settings(db: Session = Depends(get_db)) -> Dict[str, Any]:
    db_health = check_db_health(db)
    sources = db.query(DataSource).all()
    models = db.query(ModelRegistry).all()
    return {
        "application": {
            "name": settings.APP_NAME,
            "subtitle": settings.APP_SUBTITLE,
            "tagline": settings.APP_TAGLINE,
            "version": settings.APP_VERSION,
            "environment": settings.APP_ENV,
            "development_env": settings.DEVELOPMENT_ENV,
            "team": settings.TEAM_NAME,
            "team_members": settings.TEAM_MEMBERS,
        },
        "model_configuration": {
            "llm_provider": settings.LLM_PROVIDER,
            "model_identifier": settings.MODEL_IDENTIFIER,
            "model_version": settings.MODEL_VERSION,
            "prompt_version": settings.PROMPT_VERSION,
            "vector_backend": settings.VECTOR_BACKEND,
            "openai_key_configured": bool(settings.OPENAI_API_KEY),
            "google_key_configured": bool(settings.GOOGLE_API_KEY),
            "registered_models": [
                {
                    "model_id": m.model_id,
                    "provider": m.provider,
                    "model_version": m.model_version,
                    "prompt_version": m.prompt_version,
                    "is_active": m.is_active,
                }
                for m in models
            ],
        },
        "agent_configuration": {
            "total_agents": 10,
            "max_retries": settings.MAX_AGENT_RETRIES,
            "timeout_seconds": settings.AGENT_TIMEOUT_SECONDS,
            "data_retention_days": settings.DATA_RETENTION_DAYS,
            "orchestrator": "LangGraph StateGraph",
        },
        "database_status": db_health,
        "security_status": get_readonly_policy_status(),
        "connectors": [
            {
                "name": s.name,
                "source_type": s.source_type,
                "mode": s.mode,
                "endpoint_masked": s.endpoint_masked,
                "is_read_only": s.is_read_only,
                "status": s.status,
            }
            for s in sources
        ],
        "recent_otel_spans": get_recent_otel_spans(10),
    }


# ---------------------------------------------------------------------------
# Signals & Incident Intake (Section 12)
# ---------------------------------------------------------------------------

@router.post("/api/signals")
@router.post("/api/v1/signals")
def ingest_signal(req: SignalCreateRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        authorize_action(req.role, "trigger:investigation")
    except ReadOnlyPolicyError as exc:
        SECURITY_BLOCKS_TOTAL.labels(policy_type="rbac").inc()
        raise HTTPException(status_code=403, detail=str(exc))

    sig_row = _persist_custom_signal(db, req)
    return {
        "signal_id": sig_row.signal_id,
        "title": sig_row.title,
        "service_name": sig_row.service_name,
        "metric_name": sig_row.metric_name,
        "observed_value": sig_row.observed_value,
        "baseline_mean": sig_row.baseline_mean,
        "timestamp": sig_row.signal_timestamp.isoformat(),
        "source": sig_row.source,
        "is_simulated": sig_row.is_simulated,
        "normalized_payload": sig_row.normalized_payload,
    }


@router.post("/api/incidents")
@router.post("/api/v1/incidents")
def create_incident(req: IncidentCreateRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        authorize_action(req.role, "trigger:investigation")
    except ReadOnlyPolicyError as exc:
        SECURITY_BLOCKS_TOTAL.labels(policy_type="rbac").inc()
        raise HTTPException(status_code=403, detail=str(exc))

    sanitized_summary, _ = sanitize_untrusted_payload(req.summary)
    inc_id = f"SEY-INC-{uuid.uuid4().hex[:6].upper()}"
    sig_id = req.signal_id
    if not sig_id:
        sig_row = _persist_custom_signal(
            db,
            SignalCreateRequest(
                title=req.title,
                service_name=req.service_name,
                metric_name=req.metric_name,
                observed_value=req.observed_value if req.observed_value is not None else 50.0,
                baseline_mean=req.baseline_mean,
                timestamp=req.timestamp,
                source=req.signal_source,
                raw_message=str(sanitized_summary),
                is_simulated=req.is_simulated,
                actor=req.actor,
                role=req.role,
            ),
        )
        sig_id = sig_row.signal_id
        raw_sig = sig_row.normalized_payload
    else:
        sig_row = db.query(Signal).filter(Signal.signal_id == sig_id).first()
        if not sig_row:
            raise HTTPException(status_code=404, detail=f"Signal {sig_id} not found")
        raw_sig = sig_row.normalized_payload

    inc = Incident(
        incident_id=inc_id,
        signal_ref_id=sig_id,
        title=req.title,
        summary=str(sanitized_summary),
        signal_source=req.signal_source,
        affected_services=[req.service_name],
        failure_domain="pending_classification",
        severity="MEDIUM",
        status="OPEN",
        is_simulated=req.is_simulated,
        detected_at=_parse_ts(req.timestamp),
        raw_signal_json=raw_sig,
    )
    db.add(inc)
    record_audit_event(
        db,
        actor=req.actor,
        action_type="INCIDENT_CREATED",
        resource_type="incident",
        resource_id=inc_id,
        policy_check_passed=True,
        details={"signal_id": sig_id, "service_name": req.service_name},
    )
    db.commit()
    return {
        "incident_id": inc.incident_id,
        "signal_id": sig_id,
        "title": inc.title,
        "status": inc.status,
        "service_name": req.service_name,
        "detected_at": inc.detected_at.isoformat(),
    }


@router.post("/api/v1/incidents/{incident_id}/investigate")
@router.post("/api/incidents/{incident_id}/investigate")
def investigate_existing_incident(
    incident_id: str,
    req: Optional[InvestigateIncidentRequest] = None,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    body = req or InvestigateIncidentRequest()
    try:
        authorize_action(body.role, "trigger:investigation")
    except ReadOnlyPolicyError as exc:
        SECURITY_BLOCKS_TOTAL.labels(policy_type="rbac").inc()
        raise HTTPException(status_code=403, detail=str(exc))

    inc = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")

    signal = dict(inc.raw_signal_json or {})
    signal["incident_id"] = inc.incident_id
    if "service_name" not in signal:
        signal["service_name"] = (inc.affected_services or ["unknown-service"])[0]

    result = run_autonomous_investigation(
        db,
        signal=signal,
        level=body.level,
        actor=body.actor,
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


# ---------------------------------------------------------------------------
# Command Center Overview & Monitoring
# ---------------------------------------------------------------------------

@router.get("/api/dashboard/overview")
@router.get("/api/v1/dashboard/overview")
def get_dashboard_overview(db: Session = Depends(get_db)) -> Dict[str, Any]:
    incidents = db.query(Incident).order_by(Incident.detected_at.desc()).all()
    anomalies = db.query(Anomaly).order_by(Anomaly.detected_at.desc()).all()
    investigations = db.query(Investigation).order_by(Investigation.started_at.desc()).all()
    packages = db.query(ApprovalPackage).order_by(ApprovalPackage.created_at.desc()).all()
    services = db.query(MonitoredService).all()
    evidence_count = db.query(EvidenceRecord).count()
    audit_count = db.query(AuditLog).count()
    confidences = db.query(ConfidenceAssessment).all()
    agent_runs = db.query(AgentExecution).order_by(AgentExecution.started_at.desc()).limit(100).all()

    avg_confidence = (
        round(sum(c.overall_score for c in confidences) / len(confidences), 4)
        if confidences
        else 0.0
    )
    measured_durations = [inv.latency_ms for inv in investigations if inv.latency_ms is not None]
    avg_duration_ms = round(sum(measured_durations) / len(measured_durations), 2) if measured_durations else None

    severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for inc in incidents:
        severity_counts[inc.severity] = severity_counts.get(inc.severity, 0) + 1

    domain_counts: Dict[str, int] = {}
    for inc in incidents:
        domain_counts[inc.failure_domain] = domain_counts.get(inc.failure_domain, 0) + 1

    agent_summary: Dict[str, Dict[str, Any]] = {}
    for ex in agent_runs:
        if ex.agent_name not in agent_summary:
            agent_summary[ex.agent_name] = {
                "agent_name": ex.agent_name,
                "step_order": ex.step_order,
                "status": ex.status,
                "duration_ms": ex.duration_ms,
                "runs": 1,
            }
        else:
            agent_summary[ex.agent_name]["runs"] += 1

    pending_statuses = {"PENDING_HUMAN_APPROVAL", "PENDING_APPROVAL", "MORE_EVIDENCE_REQUIRED"}

    return {
        "summary": {
            "total_incidents": len(incidents),
            "active_incidents": sum(1 for i in incidents if i.status in {"OPEN", "INVESTIGATING", "DIAGNOSED", "AWAITING_APPROVAL", "PENDING_HUMAN_APPROVAL"}),
            "critical_incidents": sum(1 for i in incidents if i.severity == "CRITICAL"),
            "false_alarms_filtered": sum(1 for a in anomalies if not a.is_genuine_incident),
            "total_anomalies": len(anomalies),
            "total_investigations": len(investigations),
            "avg_investigation_duration_ms": avg_duration_ms,
            "evidence_records_collected": evidence_count,
            "monitored_services": len(services),
            "pending_approvals": sum(1 for p in packages if p.status in pending_statuses),
            "average_confidence": avg_confidence,
            "audit_events_recorded": audit_count,
        },
        "severity_breakdown": severity_counts,
        "domain_breakdown": domain_counts,
        "agent_execution_status": sorted(agent_summary.values(), key=lambda x: x["step_order"]),
        "system_health": {
            "api": "HEALTHY",
            "database": check_db_health(db),
            "read_only_mode": True,
            "execution_permitted": False,
        },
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
                "execution_permitted": p.execution_permitted,
                "created_at": p.created_at.isoformat() if p.created_at else "",
            }
            for p in packages[:6]
        ],
    }


@router.get("/api/monitoring/live")
@router.get("/api/v1/monitoring/live")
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
        elif ev.event_type in {"log", "config_change", "deployment", "schema_metadata"}:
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
                "component_type": s.component_type,
                "tier": s.tier,
                "health_status": s.health_status,
                "is_simulated": s.is_simulated,
            }
            for s in services
        ],
        "metric_series": metric_points[-60:],
        "recent_events": list(reversed(recent_logs[-25:])),
    }


@router.get("/api/anomalies")
@router.get("/api/v1/anomalies")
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


# ---------------------------------------------------------------------------
# Incidents & Sub-Resources (Section 12)
# ---------------------------------------------------------------------------

@router.get("/api/incidents")
@router.get("/api/v1/incidents")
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


@router.get("/api/incidents/{incident_id}")
@router.get("/api/v1/incidents/{incident_id}")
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
    agent_runs = (
        db.query(AgentExecution)
        .filter(AgentExecution.investigation_id == latest_inv.investigation_id)
        .order_by(AgentExecution.step_order.asc())
        .all()
        if latest_inv
        else []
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
            "evidence_dna_graph": (latest_inv.state_checkpoint_json or {}).get("evidence_dna_graph", {}),
            "validation_result": (latest_inv.state_checkpoint_json or {}).get("validation_result", {}),
            "remediation_advisory": (latest_inv.state_checkpoint_json or {}).get("remediation_advisory", {}),
            "vector_retrieval_matches": (latest_inv.state_checkpoint_json or {}).get("vector_retrieval_matches", []),
            "reasoning_trace": latest_inv.reasoning_trace_json,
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
                for e in agent_runs
            ],
        }
        if latest_inv
        else None,
        "evidence": [
            {
                "evidence_id": e.short_id or (e.evidence_id.split("-")[-1] if "-" in e.evidence_id else e.evidence_id),
                "full_evidence_id": e.evidence_id,
                "source_type": e.source_type,
                "source_name": e.source_name,
                "timestamp": e.timestamp,
                "retrieval_timestamp": e.retrieval_timestamp,
                "collection_method": e.collection_method,
                "reference_id": e.reference_id,
                "content_hash": e.content_hash,
                "trust_classification": e.trust_classification,
                "summary": e.summary,
                "retrieved_content": e.retrieved_content,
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
                "supporting_requirements": h.supporting_requirements,
                "contradicting_requirements": h.contradicting_requirements,
                "missing_evidence": h.missing_evidence,
                "temporal_consistency": h.temporal_consistency,
                "dependency_consistency": h.dependency_consistency,
                "confidence_score": h.confidence_score,
                "evidence_status": h.evidence_status,
                "status": h.status,
                "rank": h.rank,
            }
            for h in hypotheses
        ],
        "diagnosis": {
            "report_id": diag.report_id,
            "probable_root_cause": diag.probable_root_cause,
            "causal_chain": diag.causal_chain,
            "causal_explanation": diag.causal_explanation,
            "status": diag.status,
            "cited_evidence_ids": diag.cited_evidence_ids,
            "contradictory_evidence_ids": diag.contradictory_evidence_ids,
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
            "execution_permitted": pkg.execution_permitted,
            "package_json": pkg.package_json,
            "report_markdown": pkg.report_markdown,
        }
        if pkg
        else None,
    }


@router.post("/api/incidents/investigate")
@router.post("/api/v1/incidents/investigate")
def trigger_investigation(req: InvestigateSignalRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        authorize_action(req.role, "trigger:investigation")
    except ReadOnlyPolicyError as exc:
        SECURITY_BLOCKS_TOTAL.labels(policy_type="rbac").inc()
        raise HTTPException(status_code=403, detail=str(exc))

    all_scenarios = {s.scenario_key: s for s in STANDARD_SCENARIOS + UNSEEN_EVALUATION_SCENARIOS}

    if req.scenario_key:
        if req.scenario_key not in all_scenarios:
            raise HTTPException(status_code=404, detail=f"Scenario '{req.scenario_key}' not found")
        signal = materialize_scenario_telemetry(db, all_scenarios[req.scenario_key])
    elif req.signal_id:
        sig_row = db.query(Signal).filter(Signal.signal_id == req.signal_id).first()
        if not sig_row:
            raise HTTPException(status_code=404, detail=f"Signal '{req.signal_id}' not found")
        signal = dict(sig_row.normalized_payload or {})
    else:
        svc = req.service_name or "custom-workload-svc"
        metric = req.metric_name or "error_rate_pct"
        val = req.observed_value if req.observed_value is not None else 45.0
        sig_row = _persist_custom_signal(
            db,
            SignalCreateRequest(
                title=req.title or f"Inbound Signal on {svc} ({metric})",
                service_name=svc,
                metric_name=metric,
                observed_value=val,
                baseline_mean=req.baseline_mean if req.baseline_mean is not None else 1.0,
                timestamp=req.timestamp,
                source=req.source or "API Signal Ingestion [CUSTOM]",
                raw_message=req.raw_message or f"Anomalous {metric}={val} reported on {svc}",
                is_simulated=True,
                actor=req.actor,
                role=req.role,
            ),
        )
        signal = dict(sig_row.normalized_payload or {})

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


@router.get("/api/evidence/{incident_id}")
@router.get("/api/v1/incidents/{incident_id}/evidence")
def get_evidence_for_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(EvidenceRecord).filter(EvidenceRecord.incident_id == incident_id).all()
    return {
        "incident_id": incident_id,
        "evidence": [
            {
                "evidence_id": e.short_id or (e.evidence_id.split("-")[-1] if "-" in e.evidence_id else e.evidence_id),
                "full_evidence_id": e.evidence_id,
                "incident_id": e.incident_id,
                "source_type": e.source_type,
                "source_name": e.source_name,
                "timestamp": e.timestamp,
                "retrieval_timestamp": e.retrieval_timestamp,
                "collection_method": e.collection_method,
                "reference_id": e.reference_id,
                "content_hash": e.content_hash,
                "trust_classification": e.trust_classification,
                "summary": e.summary,
                "retrieved_content": e.retrieved_content,
                "relevance": e.relevance,
                "integrity_status": e.integrity_status,
                "is_simulated": e.is_simulated,
            }
            for e in rows
        ],
    }


@router.get("/api/v1/incidents/{incident_id}/timeline")
@router.get("/api/incidents/{incident_id}/timeline")
def get_timeline_for_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = (
        db.query(IncidentTimelineEvent)
        .filter(IncidentTimelineEvent.incident_id == incident_id)
        .order_by(IncidentTimelineEvent.timestamp.asc())
        .all()
    )
    return {
        "incident_id": incident_id,
        "timeline_events": [
            {
                "timeline_event_id": r.timeline_event_id,
                "timestamp": r.timestamp,
                "category": r.category,
                "evidence_id": r.evidence_id,
                "reference_id": r.reference_id,
                "service_name": r.service_name,
                "summary": r.summary,
                "causation_status": r.causation_status,
                "relationship": r.relationship_note,
                "note": r.confidence_note,
            }
            for r in rows
        ],
    }


@router.get("/api/v1/incidents/{incident_id}/hypotheses")
@router.get("/api/incidents/{incident_id}/hypotheses")
def get_hypotheses_for_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = (
        db.query(RootCauseHypothesis)
        .filter(RootCauseHypothesis.incident_id == incident_id)
        .order_by(RootCauseHypothesis.rank.asc())
        .all()
    )
    return {
        "incident_id": incident_id,
        "hypotheses": [
            {
                "hypothesis_id": h.hypothesis_id,
                "title": h.title,
                "description": h.description,
                "failure_domain": h.failure_domain,
                "supporting_evidence_ids": h.supporting_evidence_ids,
                "contradictory_evidence_ids": h.contradictory_evidence_ids,
                "supporting_requirements": h.supporting_requirements,
                "contradicting_requirements": h.contradicting_requirements,
                "missing_evidence": h.missing_evidence,
                "temporal_consistency": h.temporal_consistency,
                "dependency_consistency": h.dependency_consistency,
                "confidence_score": h.confidence_score,
                "evidence_status": h.evidence_status,
                "status": h.status,
                "rank": h.rank,
            }
            for h in rows
        ],
    }


@router.get("/api/root-cause/{incident_id}")
@router.get("/api/v1/incidents/{incident_id}/diagnosis")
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
            "causal_chain": diag.causal_chain,
            "causal_explanation": diag.causal_explanation,
            "cited_evidence_ids": diag.cited_evidence_ids,
            "contradictory_evidence_ids": diag.contradictory_evidence_ids,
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
                "evidence_status": h.evidence_status,
                "status": h.status,
                "rank": h.rank,
                "supporting_evidence_ids": h.supporting_evidence_ids,
                "contradictory_evidence_ids": h.contradictory_evidence_ids,
            }
            for h in hyps
        ],
    }


@router.get("/api/v1/incidents/{incident_id}/dependencies")
@router.get("/api/dependencies")
def get_dependencies(
    incident_id: Optional[str] = None,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if incident_id:
        inv = (
            db.query(Investigation)
            .filter(Investigation.incident_id == incident_id)
            .order_by(Investigation.version.desc())
            .first()
        )
        if inv and (inv.state_checkpoint_json or {}).get("dependency_graph"):
            return (inv.state_checkpoint_json or {})["dependency_graph"]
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
                "component_type": s.component_type,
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


@router.get("/api/v1/incidents/{incident_id}/recommendations")
def get_recommendations_for_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rec = (
        db.query(RemediationRecommendation)
        .filter(RemediationRecommendation.incident_id == incident_id)
        .order_by(RemediationRecommendation.created_at.desc())
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendations not found for incident")
    risk = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.recommendation_id == rec.recommendation_id)
        .first()
    )
    impact = (
        db.query(ImpactAssessment)
        .filter(ImpactAssessment.recommendation_id == rec.recommendation_id)
        .first()
    )
    val = (
        db.query(ValidationPlan)
        .filter(ValidationPlan.recommendation_id == rec.recommendation_id)
        .first()
    )
    rb = (
        db.query(RollbackPlan)
        .filter(RollbackPlan.recommendation_id == rec.recommendation_id)
        .first()
    )
    return {
        "incident_id": incident_id,
        "recommendation_id": rec.recommendation_id,
        "recommended_action": rec.recommended_action,
        "technical_explanation": rec.technical_explanation,
        "affected_components": rec.affected_components,
        "preconditions": rec.preconditions,
        "remediation_options": rec.options_json,
        "missing_information": rec.missing_information,
        "execution_permitted": False,
        "risk_assessment": {
            "risk_severity": risk.risk_severity if risk else "MEDIUM",
            "potential_risks": risk.potential_risks if risk else [],
        },
        "impact_assessment": {
            "expected_impact": impact.expected_impact if impact else "",
            "business_impact": impact.business_impact if impact else "",
        },
        "validation_plan": {
            "validation_steps": val.validation_steps if val else [],
            "success_criteria": val.success_criteria if val else [],
        },
        "rollback_plan": {
            "rollback_steps": rb.rollback_steps if rb else [],
            "rollback_triggers": rb.rollback_triggers if rb else [],
        },
    }


@router.get("/api/v1/incidents/{incident_id}/approval-package")
def get_approval_package_for_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    pkg = (
        db.query(ApprovalPackage)
        .filter(ApprovalPackage.incident_id == incident_id)
        .order_by(ApprovalPackage.created_at.desc())
        .first()
    )
    if not pkg:
        raise HTTPException(status_code=404, detail="Approval package not found for incident")
    decisions = (
        db.query(ApprovalDecision)
        .filter(ApprovalDecision.package_id == pkg.package_id)
        .order_by(ApprovalDecision.decided_at.desc())
        .all()
    )
    return {
        "package_id": pkg.package_id,
        "incident_id": pkg.incident_id,
        "investigation_id": pkg.investigation_id,
        "version": pkg.version,
        "status": pkg.status,
        "execution_permitted": False,
        "package_json": pkg.package_json,
        "report_markdown": pkg.report_markdown,
        "decisions": [
            {
                "decision_id": d.decision_id,
                "engineer_id": d.engineer_id,
                "decision": d.decision,
                "comments": d.comments,
                "executed_remediation": d.executed_remediation,
                "decided_at": d.decided_at.isoformat() if d.decided_at else "",
            }
            for d in decisions
        ],
    }


@router.get("/api/v1/incidents/{incident_id}/approval-package/export")
@router.get("/api/approval-packages/{package_id}/export")
def export_approval_package(
    format: str = Query(default="json", pattern="^(json|md|markdown|pdf)$"),
    incident_id: Optional[str] = None,
    package_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(ApprovalPackage)
    if package_id:
        pkg = q.filter(ApprovalPackage.package_id == package_id).first()
    elif incident_id:
        pkg = q.filter(ApprovalPackage.incident_id == incident_id).order_by(ApprovalPackage.created_at.desc()).first()
    else:
        raise HTTPException(status_code=400, detail="incident_id or package_id required")

    if not pkg:
        raise HTTPException(status_code=404, detail="Approval package not found")

    fmt = format.lower()
    fname_base = f"{pkg.incident_id}_{pkg.package_id}"
    if fmt == "json":
        return Response(
            content=json.dumps(pkg.package_json, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{fname_base}_approval_package.json"'},
        )
    if fmt in {"md", "markdown"}:
        return Response(
            content=pkg.report_markdown,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{fname_base}_approval_report.md"'},
        )
    pdf_bytes = render_approval_package_pdf(pkg.package_json)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname_base}_approval_report.pdf"'},
    )


# ---------------------------------------------------------------------------
# Investigations, Agents, Reports, Approvals, Audit, Scenarios
# ---------------------------------------------------------------------------

@router.get("/api/investigations")
@router.get("/api/v1/investigations")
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


@router.get("/api/investigations/{investigation_id}")
@router.get("/api/v1/investigations/{investigation_id}")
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


@router.get("/api/agents/status")
@router.get("/api/v1/agents/status")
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
        "orchestrator": "LangGraph StateGraph (10 Modular Specialized Agents)",
        "agents": sorted(agents_summary.values(), key=lambda x: x["step_order"]),
        "recent_executions": [
            {
                "execution_id": e.execution_id,
                "investigation_id": e.investigation_id,
                "incident_id": e.incident_id,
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


@router.get("/api/reports")
@router.get("/api/v1/reports")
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


@router.get("/api/security/audit")
@router.get("/api/v1/audit")
def get_security_audit(db: Session = Depends(get_db)) -> Dict[str, Any]:
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(150).all()
    tool_calls = db.query(ToolCallRecord).order_by(ToolCallRecord.called_at.desc()).limit(100).all()
    decisions = db.query(ApprovalDecision).order_by(ApprovalDecision.decided_at.desc()).limit(50).all()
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
        ],
        "tool_calls": [
            {
                "tool_call_id": tc.tool_call_id,
                "incident_id": tc.incident_id,
                "agent_name": tc.agent_name,
                "tool_name": tc.tool_name,
                "access_level": tc.access_level,
                "status": tc.status,
                "record_count": tc.record_count,
                "duration_ms": tc.duration_ms,
                "injections_neutralized": tc.injections_neutralized,
                "called_at": tc.called_at.isoformat() if tc.called_at else "",
            }
            for tc in tool_calls
        ],
        "approval_decisions": [
            {
                "decision_id": d.decision_id,
                "package_id": d.package_id,
                "incident_id": d.incident_id,
                "engineer_id": d.engineer_id,
                "reviewer_role": d.reviewer_role,
                "decision": d.decision,
                "comments": d.comments,
                "executed_remediation": d.executed_remediation,
                "decided_at": d.decided_at.isoformat() if d.decided_at else "",
            }
            for d in decisions
        ],
    }


@router.get("/api/v1/audit/{incident_id}")
@router.get("/api/security/audit/{incident_id}")
def get_audit_for_incident(incident_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.resource_id == incident_id)
        .order_by(AuditLog.timestamp.desc())
        .all()
    )
    tool_calls = (
        db.query(ToolCallRecord)
        .filter(ToolCallRecord.incident_id == incident_id)
        .order_by(ToolCallRecord.called_at.desc())
        .all()
    )
    agent_runs = (
        db.query(AgentExecution)
        .filter(AgentExecution.incident_id == incident_id)
        .order_by(AgentExecution.step_order.asc())
        .all()
    )
    decisions = (
        db.query(ApprovalDecision)
        .filter(ApprovalDecision.incident_id == incident_id)
        .order_by(ApprovalDecision.decided_at.desc())
        .all()
    )
    return {
        "incident_id": incident_id,
        "audit_logs": [
            {
                "audit_id": l.audit_id,
                "actor": l.actor,
                "action_type": l.action_type,
                "resource_type": l.resource_type,
                "access_mode": l.access_mode,
                "tool_name": l.tool_name,
                "policy_check_passed": l.policy_check_passed,
                "details": l.details_json,
                "timestamp": l.timestamp.isoformat() if l.timestamp else "",
            }
            for l in logs
        ],
        "tool_calls": [
            {
                "tool_call_id": tc.tool_call_id,
                "tool_name": tc.tool_name,
                "access_level": tc.access_level,
                "status": tc.status,
                "record_count": tc.record_count,
                "duration_ms": tc.duration_ms,
                "called_at": tc.called_at.isoformat() if tc.called_at else "",
            }
            for tc in tool_calls
        ],
        "agent_runs": [
            {
                "execution_id": a.execution_id,
                "agent_name": a.agent_name,
                "step_order": a.step_order,
                "status": a.status,
                "duration_ms": a.duration_ms,
                "output_summary": a.output_summary,
            }
            for a in agent_runs
        ],
        "approval_decisions": [
            {
                "decision_id": d.decision_id,
                "engineer_id": d.engineer_id,
                "decision": d.decision,
                "comments": d.comments,
                "executed_remediation": d.executed_remediation,
                "decided_at": d.decided_at.isoformat() if d.decided_at else "",
            }
            for d in decisions
        ],
    }


@router.get("/api/security/readonly-status")
@router.get("/api/v1/security/readonly-status")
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


@router.get("/api/approvals")
@router.get("/api/v1/approval-packages")
def list_approval_packages(db: Session = Depends(get_db)) -> Dict[str, Any]:
    pkgs = db.query(ApprovalPackage).order_by(ApprovalPackage.created_at.desc()).all()
    decisions = db.query(ApprovalDecision).order_by(ApprovalDecision.decided_at.desc()).all()
    dec_by_pkg: Dict[str, List[Dict[str, Any]]] = {}
    for d in decisions:
        dec_by_pkg.setdefault(d.package_id, []).append({
            "decision_id": d.decision_id,
            "engineer_id": d.engineer_id,
            "reviewer_role": d.reviewer_role,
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
                "execution_permitted": p.execution_permitted,
                "package_json": p.package_json,
                "report_markdown": p.report_markdown,
                "decisions": dec_by_pkg.get(p.package_id, []),
                "created_at": p.created_at.isoformat() if p.created_at else "",
            }
            for p in pkgs
        ]
    }


@router.post("/api/approval/{package_id}/decision")
@router.post("/api/v1/approval-packages/{package_id}/decision")
def record_approval_decision(
    package_id: str,
    req: ApprovalDecisionRequest,
    x_reviewer_role: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Record a human approval decision. NEVER executes operational remediation."""
    effective_role = x_reviewer_role or req.role
    try:
        authorize_action(effective_role, "record:approval_decision")
    except ReadOnlyPolicyError as exc:
        SECURITY_BLOCKS_TOTAL.labels(policy_type="rbac_approval").inc()
        record_audit_event(
            db,
            actor=req.engineer_id,
            action_type="APPROVAL_DECISION_BLOCKED",
            resource_type="approval_package",
            resource_id=package_id,
            policy_check_passed=False,
            details={"reason": str(exc), "role": effective_role},
        )
        db.commit()
        raise HTTPException(status_code=403, detail=str(exc))

    pkg = db.query(ApprovalPackage).filter(ApprovalPackage.package_id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=404, detail=f"Approval package {package_id} not found")

    status_map = {
        "APPROVE": "APPROVED",
        "REJECT": "REJECTED",
        "REQUEST_MORE_INVESTIGATION": "MORE_EVIDENCE_REQUIRED",
    }
    pkg.status = status_map[req.decision]

    now_dt = datetime.now(timezone.utc)
    updated_json = dict(pkg.package_json or {})
    updated_json["status"] = pkg.status
    updated_json["execution_permitted"] = False
    updated_json["approval"] = {
        "status": pkg.status,
        "reviewer": req.engineer_id,
        "reviewer_role": effective_role,
        "decision": req.decision,
        "comments": req.comments,
        "timestamp": now_dt.isoformat(),
    }
    pkg.package_json = updated_json

    inc = db.query(Incident).filter(Incident.incident_id == pkg.incident_id).first()
    if inc:
        inc.status = pkg.status

    decision_row = ApprovalDecision(
        decision_id=f"DEC-{uuid.uuid4().hex[:10].upper()}",
        package_id=pkg.package_id,
        incident_id=pkg.incident_id,
        engineer_id=req.engineer_id,
        reviewer_role=effective_role,
        decision=req.decision,
        comments=req.comments,
        package_version=pkg.version,
        executed_remediation=False,
        decided_at=now_dt,
    )
    db.add(decision_row)

    record_audit_event(
        db,
        actor=req.engineer_id,
        action_type="HUMAN_APPROVAL_DECISION_RECORDED",
        resource_type="approval_package",
        resource_id=pkg.incident_id,
        policy_check_passed=True,
        details={
            "package_id": pkg.package_id,
            "decision": req.decision,
            "reviewer_role": effective_role,
            "executed_remediation": False,
            "advisory_only": True,
        },
    )
    db.commit()
    APPROVAL_DECISIONS_TOTAL.labels(decision=req.decision).inc()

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
        "reviewer_role": effective_role,
        "decision": req.decision,
        "package_status": pkg.status,
        "comments": req.comments,
        "package_version": pkg.version,
        "executed_remediation": False,
        "execution_permitted": False,
        "advisory_notice": "Decision recorded in audit log. No operational remediation was executed.",
        "decided_at": decision_row.decided_at.isoformat(),
    }


@router.get("/api/scenarios")
@router.get("/api/v1/scenarios")
def list_available_scenarios() -> Dict[str, Any]:
    return {
        "standard_scenarios": [
            {
                "scenario_key": s.scenario_key,
                "title": s.title,
                "category": s.category,
                "failure_domain": s.failure_domain,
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
                "category": s.category,
                "failure_domain": s.failure_domain,
                "primary_service": s.primary_service,
                "metric_name": s.metric_name,
                "severity": s.severity,
                "is_unseen_eval": s.is_unseen_eval,
            }
            for s in UNSEEN_EVALUATION_SCENARIOS
        ],
    }


@router.post("/api/v1/scenarios/{scenario_id}/run")
@router.post("/api/scenarios/{scenario_id}/run")
def run_scenario_by_id(
    scenario_id: str,
    req: Optional[InvestigateIncidentRequest] = None,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    body = req or InvestigateIncidentRequest()
    try:
        authorize_action(body.role, "trigger:investigation")
    except ReadOnlyPolicyError as exc:
        SECURITY_BLOCKS_TOTAL.labels(policy_type="rbac").inc()
        raise HTTPException(status_code=403, detail=str(exc))

    all_scenarios = {s.scenario_key: s for s in STANDARD_SCENARIOS + UNSEEN_EVALUATION_SCENARIOS}
    if scenario_id not in all_scenarios:
        raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found")

    signal = materialize_scenario_telemetry(db, all_scenarios[scenario_id])
    result = run_autonomous_investigation(
        db,
        signal=signal,
        level=body.level,
        actor=body.actor,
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


@router.get("/api/data-sources")
@router.get("/api/v1/data-sources")
def list_data_sources(db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(DataSource).all()
    return {
        "data_sources": [
            {
                "id": str(d.id),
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


@router.get("/api/tools")
@router.get("/api/v1/tools")
def list_investigation_tools() -> Dict[str, Any]:
    return {"tools": tool_registry.list_tools()}


@router.get("/api/evaluation/runs")
@router.get("/api/v1/evaluation/runs")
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
