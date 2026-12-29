"""Agent 04: Evidence Investigator — read-only multi-modal retrieval, hashing, and hybrid vector search."""

import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.agents.common import infer_failure_domain, record_step
from backend.evidence.provenance import build_evidence_record
from backend.intelligence.vector_retrieval import hybrid_retriever
from backend.investigation.tool_registry import tool_registry
from backend.orchestration.state import InvestigationState


def agent_04_evidence_investigator(state: InvestigationState, db: Session) -> Dict[str, Any]:
    """Gather logs, metrics, traces, schema metadata, configs, deployments, and history via read-only tools."""
    t0 = time.perf_counter()
    sig = state["normalized_signal"]
    service = sig["service_name"]
    inc_id = state["incident_id"]
    inv_id = state.get("investigation_id")
    is_sim = state.get("is_simulated", True)
    tool_calls = state.get("tool_calls_count", 0)

    logs_env = tool_registry.execute_tool(
        db, "query_logs_readonly", {"service_name": service, "limit": 20},
        incident_id=inc_id, investigation_id=inv_id,
    )
    metrics_env = tool_registry.execute_tool(
        db, "query_metrics_readonly", {"service_name": service, "limit": 40},
        incident_id=inc_id, investigation_id=inv_id,
    )
    traces_env = tool_registry.execute_tool(
        db, "query_traces_readonly", {"service_name": service, "limit": 15},
        incident_id=inc_id, investigation_id=inv_id,
    )
    schema_env = tool_registry.execute_tool(
        db, "inspect_schema_metadata_readonly", {"service_name": service, "limit": 10},
        incident_id=inc_id, investigation_id=inv_id,
    )
    config_env = tool_registry.execute_tool(
        db, "inspect_config_readonly", {"service_name": service, "limit": 10},
        incident_id=inc_id, investigation_id=inv_id,
    )
    deploy_env = tool_registry.execute_tool(
        db, "inspect_deployments_readonly", {"service_name": service, "limit": 10},
        incident_id=inc_id, investigation_id=inv_id,
    )
    hist_env = tool_registry.execute_tool(
        db,
        "search_historical_incidents_readonly",
        {"failure_domain": state.get("failure_domain"), "exclude_incident_id": inc_id, "limit": 10},
        incident_id=inc_id,
        investigation_id=inv_id,
    )
    tool_calls += 7

    evidence: List[Dict[str, Any]] = []
    missing_sources: List[str] = []
    ev_idx = 1

    # 1. Logs (detect both supporting error logs and explicit contradictory/healthy logs)
    error_logs = [r for r in logs_env.records if r.get("severity") in {"ERROR", "CRITICAL", "WARN"}]
    info_logs = [r for r in logs_env.records if r.get("severity") == "INFO"]
    if error_logs:
        for rec in error_logs[:4]:
            p = rec.get("payload") or {}
            is_contra_payload = bool(p.get("contradictory_flag"))
            rel = "contradictory" if (is_contra_payload or not state.get("is_genuine_incident")) else "supporting"
            msg = p.get("message", "")
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "log",
                    "opensearch_readonly [SIMULATED]" if rec.get("is_simulated") else "opensearch_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    f"[{p.get('error_code', 'ERR')}] {msg}",
                    relevance=rel,
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                    collection_method="query_logs_readonly (OpenSearch GET / SELECT)",
                    retrieved_content=msg,
                )
            )
            ev_idx += 1
    if info_logs and (not error_logs or any((r.get("payload") or {}).get("contradictory_flag") for r in info_logs)):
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
                f"Healthy/Contradictory INFO log observed: {p.get('message', 'no errors')}",
                relevance="contradictory" if state.get("is_genuine_incident") else "supporting",
                raw_observation=rec,
                is_simulated=bool(rec.get("is_simulated", is_sim)),
                collection_method="query_logs_readonly (OpenSearch GET / SELECT)",
                retrieved_content=p.get("message", ""),
            )
        )
        ev_idx += 1
    elif not error_logs and not info_logs:
        missing_sources.append("logs")

    # 2. Metrics (peak anomaly point)
    if metrics_env.records:
        peak_rec = max(
            metrics_env.records,
            key=lambda r: float((r.get("payload") or {}).get("value", 0.0)),
        )
        p = peak_rec.get("payload") or {}
        summary = (
            f"Metric {p.get('metric_name')} reached {p.get('value')} "
            f"(baseline ~{p.get('baseline_mean')}; Z={state.get('anomaly_assessment', {}).get('z_score')})"
        )
        evidence.append(
            build_evidence_record(
                ev_idx,
                inc_id,
                "metric",
                "prometheus_readonly [SIMULATED]" if peak_rec.get("is_simulated") else "prometheus_readonly",
                peak_rec.get("timestamp", ""),
                peak_rec["event_id"],
                summary,
                relevance="supporting",
                raw_observation=peak_rec,
                is_simulated=bool(peak_rec.get("is_simulated", is_sim)),
                collection_method="query_metrics_readonly (Prometheus GET / SELECT)",
                retrieved_content=summary,
            )
        )
        ev_idx += 1
    else:
        missing_sources.append("metrics")

    # 3. Traces
    if traces_env.records:
        for rec in traces_env.records[:2]:
            p = rec.get("payload") or {}
            is_err = p.get("status_code") == "ERROR"
            rel = "supporting" if (is_err and state.get("is_genuine_incident")) else (
                "supporting" if (not is_err and not state.get("is_genuine_incident")) else "contradictory"
            )
            summary = f"Span {p.get('span_name')} status={p.get('status_code')} duration={p.get('duration_ms')}ms target={p.get('downstream_target')}"
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "trace",
                    "opentelemetry_readonly [SIMULATED]" if rec.get("is_simulated") else "opentelemetry_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    summary,
                    relevance=rel,
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                    collection_method="query_traces_readonly (OpenTelemetry GET / SELECT)",
                    retrieved_content=summary,
                )
            )
            ev_idx += 1
    else:
        missing_sources.append("traces")

    # 4. Schema Metadata (explicitly separated for schema evolution & data contracts)
    if schema_env.records:
        for rec in schema_env.records[:2]:
            p = rec.get("payload") or {}
            summary = (
                f"Schema diff on {p.get('entity', service)}: removed/renamed '{p.get('removed_field')}' -> "
                f"'{p.get('added_field')}' ({p.get('schema_version', 'vNext')}); "
                f"stale consumer ref in {p.get('downstream_reference', service)}"
            )
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "schema",
                    "schema_registry_readonly [SIMULATED]" if rec.get("is_simulated") else "schema_registry_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    summary,
                    relevance="supporting",
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                    collection_method="inspect_schema_metadata_readonly (Schema Registry GET / SELECT)",
                    retrieved_content=str(p),
                )
            )
            ev_idx += 1

    # 5. Config changes
    if config_env.records:
        for rec in config_env.records[:2]:
            p = rec.get("payload") or {}
            summary = f"Config change ({p.get('commit_ref', 'n/a')}): {p.get('summary', '')}"
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "config",
                    "gcp_config_readonly [SIMULATED]" if rec.get("is_simulated") else "gcp_config_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    summary,
                    relevance="supporting",
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                    collection_method="inspect_config_readonly (Config Audit GET / SELECT)",
                    retrieved_content=p.get("summary", ""),
                )
            )
            ev_idx += 1

    # 6. Deployments
    if deploy_env.records:
        for rec in deploy_env.records[:2]:
            p = rec.get("payload") or {}
            summary = f"Deployment ({p.get('commit_ref', 'n/a')}): {p.get('summary', '')}"
            evidence.append(
                build_evidence_record(
                    ev_idx,
                    inc_id,
                    "deployment",
                    "deployment_metadata_readonly [SIMULATED]" if rec.get("is_simulated") else "deployment_metadata_readonly",
                    rec.get("timestamp", ""),
                    rec["event_id"],
                    summary,
                    relevance="supporting",
                    raw_observation=rec,
                    is_simulated=bool(rec.get("is_simulated", is_sim)),
                    collection_method="inspect_deployments_readonly (Release Metadata GET / SELECT)",
                    retrieved_content=p.get("summary", ""),
                )
            )
            ev_idx += 1

    # 7. Hybrid Vector Retrieval over Historical Incidents
    query_text = f"{sig.get('title', '')} {sig.get('metric_name', '')} {' '.join(e['summary'] for e in evidence)}"
    hist_docs = [
        {
            "incident_id": h["incident_id"],
            "title": h.get("title", ""),
            "summary": h.get("summary", ""),
            "content": f"{h.get('title', '')} {h.get('summary', '')} {h.get('failure_domain', '')}",
            "source_type": "history",
            "failure_domain": h.get("failure_domain"),
            "detected_at": h.get("detected_at", ""),
            "affected_services": h.get("affected_services", []),
            "is_simulated": h.get("is_simulated", True),
        }
        for h in hist_env.records
    ]
    vector_matches = hybrid_retriever.search(
        query=query_text,
        documents=hist_docs,
        top_k=2,
        exclude_incident_id=inc_id,
    )
    for h in vector_matches:
        evidence.append(
            build_evidence_record(
                ev_idx,
                inc_id,
                "history",
                "incident_history_hybrid_vector_readonly",
                h.get("detected_at", ""),
                h["incident_id"],
                (
                    f"Historical {h.get('failure_domain')} incident on {h.get('affected_services')}: "
                    f"{h.get('title')} (hybrid_score={h.get('hybrid_score')})"
                ),
                relevance="supporting",
                raw_observation=h,
                is_simulated=bool(h.get("is_simulated", True)),
                collection_method="search_historical_incidents_readonly + FAISS Hybrid Vector Search",
                retrieved_content=h.get("summary", ""),
            )
        )
        ev_idx += 1

    # Refine failure domain using current incident evidence (excluding historical incident summaries)
    combined_text = " ".join(ev["summary"] for ev in evidence if ev.get("source_type") != "history")
    refined_domain = (
        infer_failure_domain(combined_text, sig["metric_name"])
        if state.get("is_genuine_incident")
        else "benign_operational_variance"
    )

    updates = record_step(
        state,
        agent_name="Agent 04: Evidence Investigator",
        step_order=4,
        started=t0,
        input_summary=f"Queried 7 read-only tools + FAISS hybrid retrieval for {service}",
        output_summary=f"Collected {len(evidence)} hashed evidence items; missing={missing_sources}; domain={refined_domain}",
        reasoning_note=(
            f"Executed 7 read-only tools and hybrid FAISS+keyword search. Retrieved {len(evidence)} SHA-256 hashed "
            f"records (trust-classified as untrusted data); missing={missing_sources}."
        ),
        tokens_used=165,
    )
    updates["evidence_records"] = evidence
    updates["missing_sources"] = missing_sources
    updates["missing_information"] = list(missing_sources)
    updates["vector_retrieval_matches"] = vector_matches
    updates["failure_domain"] = refined_domain
    updates["classification"] = refined_domain
    updates["tool_calls_count"] = tool_calls
    return updates
