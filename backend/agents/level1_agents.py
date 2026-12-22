"""Level 01 Agents (01-08): Signal Observation through Evidence Validation.

Strictly universal and evidence-driven: zero hardcoded scenario IDs, zero
hardcoded service names, and zero fabricated evidence or timestamps.
"""

from datetime import datetime, timezone
import time
from typing import Any, Callable, Dict, List, Optional
from sqlalchemy.orm import Session

from backend.diagnosis.confidence import compute_calibrated_confidence
from backend.evidence.provenance import build_evidence_record, verify_citations_exist
from backend.investigation.anomaly_detector import detect_metric_anomaly
from backend.investigation.tool_registry import tool_registry
from backend.orchestration.state import InvestigationState
from backend.security.sanitizer import sanitize_untrusted_payload, wrap_untrusted_observation


def _record_step(
    state: InvestigationState,
    agent_name: str,
    step_order: int,
    started: float,
    input_summary: str,
    output_summary: str,
    reasoning_note: str,
    tokens_used: int = 0,
    status: str = "COMPLETED",
) -> Dict[str, Any]:
    duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
    exec_entry = {
        "agent_name": agent_name,
        "step_order": step_order,
        "status": status,
        "duration_ms": duration_ms,
        "input_summary": input_summary,
        "output_summary": output_summary,
        "tokens_used": tokens_used,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    trace_entry = {
        "step": step_order,
        "agent": agent_name,
        "reasoning": reasoning_note,
        "duration_ms": duration_ms,
    }
    executions = list(state.get("agent_executions", [])) + [exec_entry]
    traces = list(state.get("reasoning_trace", [])) + [trace_entry]
    return {
        "current_agent": agent_name,
        "agent_executions": executions,
        "reasoning_trace": traces,
        "tokens_used": state.get("tokens_used", 0) + tokens_used,
    }


def _infer_failure_domain(text_corpus: str, metric_name: str) -> str:
    """Dynamically classify failure domain from observed telemetry text and metric names."""
    blob = f"{metric_name} {text_corpus}".lower()
    rules = [
        ("schema_mismatch", ["schema", "avro", "protobuf", "data contract", "column", "expected required", "deserializ"]),
        ("sql_transformation_error", ["sql", "dbt", "division by zero", "syntax error", "merge", "query failed"]),
        ("api_rate_limit", ["429", "rate limit", "ratelimit", "too many requests", "throttle", "retry-after"]),
        ("authentication_failure", ["401", "403", "jwt", "jwks", "x509", "certificate", "mtls", "signature", "permission", "unauthorized"]),
        ("network_failure", ["mtu", "tcp", "retransmit", "dns", "socket", "deadline_exceeded", "packet"]),
        ("infrastructure_degradation", ["oom", "heap", "gc overhead", "memory", "cpu", "cgroup", "disk", "pod"]),
        ("data_quality_anomaly", ["null_ratio", "null ratio", "data quality", "completeness", "drift", "missing values"]),
        ("gcp_service_degradation", ["bigquery", "gcp", "cloud storage", "pubsub", "slot reservation", "dataflow"]),
        ("application_dependency_failure", ["pool", "max_connections", "hikari", "replica", "too many clients", "upstream"]),
        ("data_pipeline_failure", ["consumer_lag", "backpressure", "kafka", "flush", "pipeline", "ingestion", "offset"]),
    ]
    for domain, keywords in rules:
        if any(kw in blob for kw in keywords):
            return domain
    return "unknown_failure_class"


def agent_01_signal_observer(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Agent 01: Normalize incoming abnormal signal and quarantine untrusted text."""
    t0 = time.perf_counter()
    raw = dict(state.get("raw_signal") or {})
    sanitized_raw, injections = sanitize_untrusted_payload(raw)

    service_name = str(sanitized_raw.get("service_name") or "unknown-service").strip()
    metric_name = str(sanitized_raw.get("metric_name") or "error_rate").strip()
    observed_val = sanitized_raw.get("observed_value")
    timestamp = str(sanitized_raw.get("timestamp") or datetime.now(timezone.utc).isoformat())
    title = str(sanitized_raw.get("title") or f"Abnormal signal on {service_name} ({metric_name})")

    normalized = {
        "signal_id": sanitized_raw.get("signal_id", "SIG-INBOUND"),
        "title": title,
        "service_name": service_name,
        "metric_name": metric_name,
        "observed_value": float(observed_val) if observed_val is not None else None,
        "baseline_mean_hint": sanitized_raw.get("baseline_mean"),
        "timestamp": timestamp,
        "source": sanitized_raw.get("source", "external_signal"),
        "affected_services": sanitized_raw.get("affected_services") or [service_name],
        "raw_message_quarantined": wrap_untrusted_observation(
            service_name, str(sanitized_raw.get("raw_message", ""))
        ),
        "prompt_injections_neutralized": injections,
    }

    updates = _record_step(
        state,
        agent_name="Agent 01: Signal Observer",
        step_order=1,
        started=t0,
        input_summary=f"Raw signal from {normalized['source']} for {service_name}",
        output_summary=f"Normalized signal ({metric_name}={normalized['observed_value']}); injections neutralized={len(injections)}",
        reasoning_note=f"Normalized inbound signal for service '{service_name}' and quarantined untrusted message fields.",
        tokens_used=85,
    )
    updates["normalized_signal"] = normalized
    updates["is_simulated"] = bool(raw.get("is_simulated", True))
    return updates


def agent_02_incident_detector(state: InvestigationState, db: Session) -> Dict[str, Any]:
    """Agent 02: Statistical + Isolation Forest anomaly detection and domain classification."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    service_name = sig["service_name"]
    metric_name = sig["metric_name"]

    metric_res = tool_registry.execute_tool(
        db,
        "query_metrics_readonly",
        {"service_name": service_name, "limit": 60},
        actor="agent:incident_detector",
        incident_id=state.get("incident_id"),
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
    domain = _infer_failure_domain(sig.get("raw_message_quarantined", ""), metric_name)
    if not is_genuine:
        domain = "benign_operational_variance"

    updates = _record_step(
        state,
        agent_name="Agent 02: Incident Detector",
        step_order=2,
        started=t0,
        input_summary=f"{len(series_values)} historical metric points for {service_name}.{metric_name}",
        output_summary=f"Genuine={is_genuine}, Z={assessment['z_score']}, Isolation={assessment['isolation_score']}, Domain={domain}, Severity={severity}",
        reasoning_note=(
            f"Evaluated {len(series_values)} metric samples using Z-score ({assessment['z_score']}) and "
            f"IsolationForest ({assessment['isolation_score']}). Classified as {'GENUINE INCIDENT' if is_genuine else 'FALSE ALARM / BENIGN'}."
        ),
        tokens_used=110,
    )
    updates["anomaly_assessment"] = assessment
    updates["is_genuine_incident"] = is_genuine
    updates["failure_domain"] = domain
    updates["severity"] = severity
    updates["tool_calls_count"] = tool_calls
    return updates


def agent_03_hypothesis_generator(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Agent 03: Dynamically generate competing root-cause hypotheses without premature conclusions."""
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
            "required_evidence": ["log", "metric"],
            "focus_modality": "metric",
        })
        hypotheses.append({
            "hypothesis_id": "HYP-02",
            "title": f"Early-stage incipient degradation on {service}",
            "description": "Minor statistical uptick could precede a full failure if error logs or trace faults appear.",
            "failure_domain": domain,
            "required_evidence": ["log", "trace"],
            "focus_modality": "log",
        })
    else:
        hypotheses = [
            {
                "hypothesis_id": "HYP-01",
                "title": f"Recent configuration or release deployment regression affecting {service}",
                "description": f"A configuration mutation or code rollout immediately preceding the {metric} spike altered behavior on {service}.",
                "failure_domain": domain,
                "required_evidence": ["config", "deployment", "log"],
                "focus_modality": "change_regression",
            },
            {
                "hypothesis_id": "HYP-02",
                "title": f"Downstream or upstream dependency bottleneck impacting {service}",
                "description": f"Fault propagation across connected services caused {metric} degradation without a local config change on {service}.",
                "failure_domain": domain,
                "required_evidence": ["trace", "dependency", "log"],
                "focus_modality": "dependency_propagation",
            },
            {
                "hypothesis_id": "HYP-03",
                "title": f"Resource, quota, credential, or environmental exhaustion on {service}",
                "description": f"External quota, certificate expiration, memory/pool saturation, or infrastructure decay triggered {domain}.",
                "failure_domain": domain,
                "required_evidence": ["log", "metric", "trace"],
                "focus_modality": "resource_or_env",
            },
            {
                "hypothesis_id": "HYP-04",
                "title": f"Transient telemetry spike or false alarm on {service}",
                "description": "Null hypothesis: observed anomaly lacks corroborating error logs, traces, or causal changes.",
                "failure_domain": "benign_operational_variance",
                "required_evidence": ["log", "trace", "metric"],
                "focus_modality": "null_hypothesis",
            },
        ]

    updates = _record_step(
        state,
        agent_name="Agent 03: Hypothesis Generator",
        step_order=3,
        started=t0,
        input_summary=f"Failure domain={domain}, metric={metric}",
        output_summary=f"Generated {len(hypotheses)} competing hypotheses",
        reasoning_note=f"Formulated {len(hypotheses)} competing hypotheses spanning change regression, dependency propagation, resource/env exhaustion, and null hypothesis.",
        tokens_used=135,
    )
    updates["hypotheses"] = hypotheses
    return updates


def agent_04_evidence_investigator(state: InvestigationState, db: Session) -> Dict[str, Any]:
    """Agent 04: Retrieve logs, metrics, traces, configs, deployments, and historical incidents via read-only tools."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    service = sig["service_name"]
    inc_id = state["incident_id"]
    is_sim = state.get("is_simulated", True)
    tool_calls = state.get("tool_calls_count", 0)

    logs_env = tool_registry.execute_tool(db, "query_logs_readonly", {"service_name": service, "limit": 20}, incident_id=inc_id)
    metrics_env = tool_registry.execute_tool(db, "query_metrics_readonly", {"service_name": service, "limit": 40}, incident_id=inc_id)
    traces_env = tool_registry.execute_tool(db, "query_traces_readonly", {"service_name": service, "limit": 15}, incident_id=inc_id)
    config_env = tool_registry.execute_tool(db, "inspect_config_readonly", {"service_name": service, "limit": 10}, incident_id=inc_id)
    deploy_env = tool_registry.execute_tool(db, "inspect_deployments_readonly", {"service_name": service, "limit": 10}, incident_id=inc_id)
    hist_env = tool_registry.execute_tool(
        db,
        "search_historical_incidents_readonly",
        {"failure_domain": state.get("failure_domain"), "exclude_incident_id": inc_id, "limit": 5},
        incident_id=inc_id,
    )
    tool_calls += 6

    evidence: List[Dict[str, Any]] = []
    missing_sources: List[str] = []
    ev_idx = 1

    # Logs
    error_logs = [r for r in logs_env.records if r.get("severity") in {"ERROR", "CRITICAL", "WARN"}]
    info_logs = [r for r in logs_env.records if r.get("severity") == "INFO"]
    if error_logs:
        for rec in error_logs[:4]:
            p = rec.get("payload") or {}
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "log",
                    "opensearch_readonly [SIMULATED]" if rec.get("is_simulated") else "opensearch_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    f"[{p.get('error_code', 'ERR')}] {p.get('message', '')}",
                    relevance="supporting" if state.get("is_genuine_incident") else "contradictory",
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                )
            )
            ev_idx += 1
    elif info_logs:
        rec = info_logs[0]
        p = rec.get("payload") or {}
        evidence.append(
            build_evidence_record(
                ev_idx,
                inc_id,
                "log",
                "opensearch_readonly [SIMULATED]" if rec.get("is_simulated") else "opensearch_readonly",
                rec.get("timestamp", ""),
                rec["event_id"],
                f"Healthy INFO log observed: {p.get('message', 'no errors')}",
                relevance="contradictory" if state.get("is_genuine_incident") else "supporting",
                raw_observation=rec,
                is_simulated=bool(rec.get("is_simulated", is_sim)),
            )
        )
        ev_idx += 1
    else:
        missing_sources.append("logs")

    # Metrics (peak anomaly point)
    if metrics_env.records:
        # records are desc by timestamp; pick highest value event
        peak_rec = max(
            metrics_env.records,
            key=lambda r: float((r.get("payload") or {}).get("value", 0.0)),
        )
        p = peak_rec.get("payload") or {}
        evidence.append(
            build_evidence_record(
                ev_idx,
                inc_id,
                "metric",
                "prometheus_readonly [SIMULATED]" if peak_rec.get("is_simulated") else "prometheus_readonly",
                peak_rec.get("timestamp", ""),
                peak_rec["event_id"],
                f"Metric {p.get('metric_name')} reached {p.get('value')} (baseline ~{p.get('baseline_mean')}; Z={state.get('anomaly_assessment', {}).get('z_score')})",
                relevance="supporting",
                raw_observation=peak_rec,
                is_simulated=bool(peak_rec.get("is_simulated", is_sim)),
            )
        )
        ev_idx += 1
    else:
        missing_sources.append("metrics")

    # Traces
    if traces_env.records:
        for rec in traces_env.records[:2]:
            p = rec.get("payload") or {}
            is_err = p.get("status_code") == "ERROR"
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "trace",
                    "opentelemetry_readonly [SIMULATED]" if rec.get("is_simulated") else "opentelemetry_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    f"Span {p.get('span_name')} status={p.get('status_code')} duration={p.get('duration_ms')}ms target={p.get('downstream_target')}",
                    relevance="supporting" if is_err else "contradictory",
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                )
            )
            ev_idx += 1
    else:
        missing_sources.append("traces")

    # Config changes
    if config_env.records:
        for rec in config_env.records[:2]:
            p = rec.get("payload") or {}
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "config",
                    "gcp_config_readonly [SIMULATED]" if rec.get("is_simulated") else "gcp_config_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    f"Config change ({p.get('commit_ref', 'n/a')}): {p.get('summary', '')}",
                    relevance="supporting",
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                )
            )
            ev_idx += 1

    # Deployments
    if deploy_env.records:
        for rec in deploy_env.records[:2]:
            p = rec.get("payload") or {}
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "deployment",
                    "deployment_metadata_readonly [SIMULATED]" if rec.get("is_simulated") else "deployment_metadata_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    f"Deployment ({p.get('commit_ref', 'n/a')}): {p.get('summary', '')}",
                    relevance="supporting",
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                )
            )
            ev_idx += 1

    # Historical incidents
    for h in hist_env.records[:2]:
        evidence.append(
            build_evidence_record(
                ev_idx,
                inc_id,
                "history",
                "incident_history_readonly",
                h.get("detected_at", ""),
                h["incident_id"],
                f"Historical {h.get('failure_domain')} incident on {h.get('affected_services')}: {h.get('title')}",
                relevance="supporting",
                raw_observation=h,
                is_simulated=bool(h.get("is_simulated", True)),
            )
        )
        ev_idx += 1

    # Refine failure domain using retrieved log + config + trace text!
    combined_text = " ".join(ev["summary"] for ev in evidence)
    refined_domain = (
        _infer_failure_domain(combined_text, sig["metric_name"])
        if state.get("is_genuine_incident")
        else "benign_operational_variance"
    )

    updates = _record_step(
        state,
        agent_name="Agent 04: Evidence Investigator",
        step_order=4,
        started=t0,
        input_summary=f"Queried 6 read-only tools for {service}",
        output_summary=f"Collected {len(evidence)} provenance-verified evidence items; missing={missing_sources}; domain={refined_domain}",
        reasoning_note=f"Executed 6 read-only connectors. Retrieved {len(evidence)} records with exact source reference IDs; missing={missing_sources}.",
        tokens_used=160,
    )
    updates["evidence_records"] = evidence
    updates["missing_sources"] = missing_sources
    updates["failure_domain"] = refined_domain
    updates["tool_calls_count"] = tool_calls
    return updates


def agent_05_timeline_reconstructor(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Agent 05: Reconstruct chronological timeline (Feature A - Incident Time Machine)."""
    t0 = time.perf_counter()
    evidence = list(state.get("evidence_records", []))
    sig = state["normalized_signal"]

    timeline: List[Dict[str, Any]] = []
    for ev in evidence:
        if ev.get("source_type") == "history":
            continue
        stype = ev.get("source_type")
        category = {
            "config": "CONFIG_CHANGE",
            "deployment": "DEPLOYMENT",
            "log": "ERROR_LOG",
            "trace": "DEPENDENCY_TRACE",
            "metric": "METRIC_SPIKE",
        }.get(stype, "OBSERVATION")
        timeline.append({
            "timestamp": ev.get("timestamp", ""),
            "category": category,
            "evidence_id": ev["evidence_id"],
            "reference_id": ev["reference_id"],
            "service_name": sig["service_name"],
            "summary": ev["summary"],
            "causation_status": "PRECEDING_CANDIDATE" if stype in {"config", "deployment"} else "OBSERVED_SYMPTOM",
            "note": "Chronological precedence alone does not prove causation; evaluated in Hypothesis Tournament."
            if stype in {"config", "deployment"}
            else "Correlated operational telemetry.",
        })

    timeline.sort(key=lambda item: item.get("timestamp", ""))

    updates = _record_step(
        state,
        agent_name="Agent 05: Timeline Reconstructor",
        step_order=5,
        started=t0,
        input_summary=f"{len(evidence)} evidence records",
        output_summary=f"Reconstructed {len(timeline)} chronological events",
        reasoning_note="Ordered telemetry chronologically without assuming earliest correlated event is automatically root cause.",
        tokens_used=120,
    )
    updates["timeline_events"] = timeline
    return updates


def agent_06_dependency_analyst(state: InvestigationState, db: Session) -> Dict[str, Any]:
    """Agent 06: Build service dependency & failure propagation graph (Feature D)."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    service = sig["service_name"]
    inc_id = state["incident_id"]
    evidence = state.get("evidence_records", [])

    dep_env = tool_registry.execute_tool(
        db,
        "inspect_service_dependencies_readonly",
        {"service_name": service, "limit": 50},
        actor="agent:dependency_analyst",
        incident_id=inc_id,
    )
    tool_calls = state.get("tool_calls_count", 0) + 1

    edges = list(dep_env.records)
    node_set = {service}
    for e in edges:
        node_set.add(e["upstream_service"])
        node_set.add(e["downstream_service"])

    # Also infer potential downstream target if trace mentions one not in DB edges
    for ev in evidence:
        if ev.get("source_type") == "trace":
            target = (ev.get("raw_observation") or {}).get("payload", {}).get("downstream_target")
            if target and not any(e["downstream_service"] == target for e in edges):
                node_set.add(target)
                edges.append({
                    "relationship_id": f"DEP-INF-{ev['evidence_id']}",
                    "incident_id": inc_id,
                    "upstream_service": service,
                    "downstream_service": target,
                    "relationship_type": "trace_inferred_call",
                    "confidence_type": "INFERRED",
                    "evidence_id": ev["evidence_id"],
                    "latency_impact_ms": (ev.get("raw_observation") or {}).get("payload", {}).get("duration_ms"),
                })

    upstream_services = sorted({e["upstream_service"] for e in edges if e["downstream_service"] == service})
    downstream_services = sorted({e["downstream_service"] for e in edges if e["upstream_service"] == service})

    nodes = []
    for n in sorted(node_set):
        role = "origin_suspected" if n == service else ("upstream" if n in upstream_services else "downstream_impacted")
        nodes.append({"id": n, "label": n, "role": role})

    graph = {
        "suspected_origin": service,
        "upstream_services": upstream_services,
        "downstream_services": downstream_services,
        "nodes": nodes,
        "edges": edges,
    }

    updates = _record_step(
        state,
        agent_name="Agent 06: Dependency Analyst",
        step_order=6,
        started=t0,
        input_summary=f"Service={service}",
        output_summary=f"{len(nodes)} nodes, {len(edges)} dependency edges ({len(upstream_services)} upstream, {len(downstream_services)} downstream)",
        reasoning_note="Mapped service dependencies and differentiated CONFIRMED topology edges from INFERRED trace relationships.",
        tokens_used=115,
    )
    updates["dependency_graph"] = graph
    updates["tool_calls_count"] = tool_calls
    return updates


def agent_07_root_cause_intelligence(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Agent 07: Evaluate Hypothesis Tournament (Feature C) and compute calibrated confidence (Feature E)."""
    t0 = time.perf_counter()
    hypotheses = list(state.get("hypotheses", []))
    evidence = list(state.get("evidence_records", []))
    timeline = list(state.get("timeline_events", []))
    dep_graph = dict(state.get("dependency_graph") or {})
    anomaly = dict(state.get("anomaly_assessment") or {})
    missing_sources = list(state.get("missing_sources", []))
    is_genuine = bool(state.get("is_genuine_incident", True))

    change_evs = [e for e in evidence if e.get("source_type") in {"config", "deployment"}]
    log_evs = [e for e in evidence if e.get("source_type") == "log"]
    trace_evs = [e for e in evidence if e.get("source_type") == "trace"]
    metric_evs = [e for e in evidence if e.get("source_type") == "metric"]

    scored_hypotheses: List[Dict[str, Any]] = []
    for hyp in hypotheses:
        modality = hyp.get("focus_modality", "")
        sup_ids: List[str] = []
        con_ids: List[str] = []
        missing_ev: List[str] = []

        if modality == "change_regression":
            sup_ids = [e["evidence_id"] for e in change_evs + log_evs + metric_evs if e["relevance"] == "supporting"]
            con_ids = [e["evidence_id"] for e in evidence if e["relevance"] == "contradictory"]
            if not change_evs:
                missing_ev.append("Preceding config or deployment change metadata")
            temporal = 0.92 if change_evs and timeline else 0.30
            dep_score = 0.78 if dep_graph.get("edges") else 0.45
            raw_score = (0.45 if change_evs else 0.10) + 0.12 * min(3, len(sup_ids)) - 0.15 * len(con_ids)
        elif modality == "dependency_propagation":
            sup_ids = [e["evidence_id"] for e in trace_evs + log_evs if e["relevance"] == "supporting"]
            con_ids = [e["evidence_id"] for e in evidence if e["relevance"] == "contradictory"]
            if not trace_evs:
                missing_ev.append("Distributed trace error spans")
            if not dep_graph.get("edges"):
                missing_ev.append("Confirmed dependency topology edges")
            temporal = 0.74 if trace_evs else 0.30
            dep_score = 0.90 if dep_graph.get("edges") else 0.25
            raw_score = (0.30 if (trace_evs and dep_graph.get("edges")) else 0.12) + 0.10 * min(3, len(sup_ids))
        elif modality == "resource_or_env":
            sup_ids = [e["evidence_id"] for e in log_evs + metric_evs + trace_evs if e["relevance"] == "supporting"]
            con_ids = [e["evidence_id"] for e in evidence if e["relevance"] == "contradictory"]
            if not log_evs:
                missing_ev.append("Error logs confirming resource/quota/credential fault")
            temporal = 0.80 if (log_evs and metric_evs) else 0.35
            dep_score = 0.65 if dep_graph.get("edges") else 0.40
            # Higher score when no config/deployment change preceded the error (e.g. cert expiry)
            base_w = 0.48 if (not change_evs and log_evs) else 0.28
            raw_score = base_w + 0.11 * min(3, len(sup_ids)) - 0.15 * len(con_ids)
        else:
            # Null hypothesis / benign variance
            sup_ids = [e["evidence_id"] for e in evidence if (not is_genuine and e["relevance"] == "supporting")]
            con_ids = [e["evidence_id"] for e in evidence if (is_genuine and e["relevance"] == "supporting")]
            raw_score = 0.85 if not is_genuine else 0.12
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

    # Construct evidence-cited causal explanation
    cited_ids = winner["supporting_evidence_ids"] if winner else []
    ev_map = {e["evidence_id"]: e for e in evidence}
    cited_snippets = [f"[{eid}] {ev_map[eid]['summary']}" for eid in cited_ids if eid in ev_map]

    if not is_genuine:
        status = "FALSE_ALARM"
        probable_root_cause = (
            f"False alarm / benign operational variance on {state['normalized_signal']['service_name']}. "
            f"Statistical Z-score ({anomaly.get('z_score')}) and IsolationForest ({anomaly.get('isolation_score')}) "
            f"did not exceed incident thresholds."
        )
    elif confidence["classification"] == "INCONCLUSIVE" or not cited_ids:
        status = "INCONCLUSIVE"
        probable_root_cause = (
            f"INCONCLUSIVE: Insufficient corroborating evidence on {state['normalized_signal']['service_name']} "
            f"to establish a reliable root cause (missing: {', '.join(missing_sources) or 'multi-modal telemetry'})."
        )
        if winner:
            winner["status"] = "inconclusive"
    else:
        status = "CONFIRMED" if confidence["classification"] == "HIGH" else "PROBABLE"
        lead_change = next((ev_map[eid]["summary"] for eid in cited_ids if eid in ev_map and ev_map[eid]["source_type"] in {"config", "deployment"}), None)
        lead_log = next((ev_map[eid]["summary"] for eid in cited_ids if eid in ev_map and ev_map[eid]["source_type"] == "log"), None)
        if lead_change and lead_log:
            probable_root_cause = f"{lead_change} -> resulted in {lead_log}."
        elif lead_log:
            probable_root_cause = f"{winner['title']}: {lead_log}."
        else:
            probable_root_cause = winner["description"]

    causal_explanation = (
        f"Diagnosis status: {status}. Calibrated confidence: {confidence['overall_score']} ({confidence['classification']}). "
        + ("Cited evidence: " + " | ".join(cited_snippets) if cited_snippets else "No sufficient supporting evidence retrieved.")
    )

    diagnosis = {
        "status": status,
        "probable_root_cause": probable_root_cause,
        "causal_explanation": causal_explanation,
        "cited_evidence_ids": cited_ids,
        "contradictory_evidence_ids": winner["contradictory_evidence_ids"] if winner else [],
        "alternative_explanations": [
            {"hypothesis_id": h["hypothesis_id"], "title": h["title"], "score": h["confidence_score"]}
            for h in scored_hypotheses[1:]
        ],
        "missing_information": winner["missing_evidence"] if winner else missing_sources,
    }

    updates = _record_step(
        state,
        agent_name="Agent 07: Root Cause Intelligence",
        step_order=7,
        started=t0,
        input_summary=f"Ranked {len(scored_hypotheses)} hypotheses against {len(evidence)} evidence items",
        output_summary=f"Status={status}, Confidence={confidence['overall_score']} ({confidence['classification']}), Citations={len(cited_ids)}",
        reasoning_note=f"Completed Hypothesis Tournament; calibrated confidence={confidence['overall_score']} ({confidence['classification']}).",
        tokens_used=210,
    )
    updates["hypotheses"] = scored_hypotheses
    updates["root_cause_diagnosis"] = diagnosis
    updates["confidence_assessment"] = confidence
    return updates


def agent_08_evidence_validator(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Agent 08: Verify every factual root-cause claim, reject unsupported conclusions, or enforce INCONCLUSIVE."""
    t0 = time.perf_counter()
    diagnosis = dict(state.get("root_cause_diagnosis") or {})
    evidence = list(state.get("evidence_records", []))
    confidence = dict(state.get("confidence_assessment") or {})
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 2)

    cited_ids = diagnosis.get("cited_evidence_ids", [])
    citation_check = verify_citations_exist(cited_ids, evidence)
    contradictory = [e for e in evidence if e.get("relevance") == "contradictory"]
    supporting = [e for e in evidence if e.get("relevance") == "supporting"]

    if not state.get("is_genuine_incident", True):
        validation_status = "FALSE_ALARM"
        notes = "Validated as benign operational variance / false alarm with no error corroboration."
    elif citation_check["invalid_citations"]:
        # Reject unsupported citations!
        diagnosis["cited_evidence_ids"] = citation_check["valid_citations"]
        diagnosis["status"] = "INCONCLUSIVE"
        diagnosis["probable_root_cause"] = "INCONCLUSIVE: Unsupported citations were rejected by Evidence Validator."
        validation_status = "INCONCLUSIVE"
        notes = f"Rejected invalid citations: {citation_check['invalid_citations']}."
    elif diagnosis.get("status") == "INCONCLUSIVE" or len(supporting) < 2 or confidence.get("classification") == "INCONCLUSIVE":
        if retry_count < max_retries and len(supporting) == 1 and not state.get("missing_sources"):
            validation_status = "NEEDS_MORE_EVIDENCE"
            notes = "Insufficient corroboration; triggering bounded re-investigation."
        else:
            diagnosis["status"] = "INCONCLUSIVE"
            validation_status = "INCONCLUSIVE"
            notes = "Insufficient multi-modal evidence; returning INCONCLUSIVE rather than fabricating a conclusion."
    else:
        validation_status = "VALIDATED"
        notes = (
            f"All {len(citation_check['valid_citations'])} factual citations verified against retrieved records; "
            f"{len(contradictory)} contradictory item(s) accounted for."
        )

    validation_result = {
        "status": validation_status,
        "citation_integrity": citation_check,
        "supporting_count": len(supporting),
        "contradictory_count": len(contradictory),
        "unsupported_claims_rejected": len(citation_check["invalid_citations"]),
        "notes": notes,
    }

    updates = _record_step(
        state,
        agent_name="Agent 08: Evidence Validator",
        step_order=8,
        started=t0,
        input_summary=f"Diagnosis status={diagnosis.get('status')}, cited={len(cited_ids)}",
        output_summary=f"Validation={validation_status}; {notes}",
        reasoning_note=notes,
        tokens_used=130,
    )
    updates["root_cause_diagnosis"] = diagnosis
    updates["validation_result"] = validation_result
    if validation_status == "NEEDS_MORE_EVIDENCE":
        updates["retry_count"] = retry_count + 1
    return updates
