"""Shared utilities, weighted dynamic failure domain classifier, and step recording for SEYONEX AI agents."""

from datetime import datetime, timezone
import time
from typing import Any, Dict, List, Tuple

from backend.intelligence.observability_telemetry import AGENT_RUNS_TOTAL
from backend.orchestration.state import InvestigationState


def record_step(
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
    ts = datetime.now(timezone.utc).isoformat()
    exec_entry = {
        "agent_name": agent_name,
        "step_order": step_order,
        "status": status,
        "duration_ms": duration_ms,
        "input_summary": input_summary,
        "output_summary": output_summary,
        "tokens_used": tokens_used,
        "timestamp": ts,
    }
    trace_entry = {
        "step": step_order,
        "agent": agent_name,
        "reasoning": reasoning_note,
        "duration_ms": duration_ms,
        "timestamp": ts,
    }
    audit_entry = {
        "timestamp": ts,
        "agent": agent_name,
        "action": "AGENT_STAGE_COMPLETED",
        "read_only": True,
        "summary": output_summary,
    }
    AGENT_RUNS_TOTAL.labels(agent_name=agent_name, status=status).inc()

    executions = list(state.get("agent_executions", [])) + [exec_entry]
    traces = list(state.get("reasoning_trace", [])) + [trace_entry]
    audits = list(state.get("audit_events", [])) + [audit_entry]
    return {
        "current_agent": agent_name,
        "agent_executions": executions,
        "reasoning_trace": traces,
        "audit_events": audits,
        "tokens_used": state.get("tokens_used", 0) + tokens_used,
    }


def infer_failure_domain(text_corpus: str, metric_name: str) -> str:
    """Dynamically classify failure domain using weighted multi-keyword evidence scoring."""
    metric_lower = (metric_name or "").lower()
    text_lower = (text_corpus or "").lower()
    blob = f"{metric_lower} {text_lower}"

    # Domain -> list of (keyword, weight)
    weighted_rules: List[Tuple[str, List[Tuple[str, float]]]] = [
        ("schema_mismatch", [
            ("schema_validation", 4.0), ("schema contract", 4.0), ("data contract", 3.5),
            ("customer_segment", 3.5), ("customer_tier", 3.5), ("field renamed", 3.5),
            ("avro", 3.0), ("protobuf", 3.0), ("deserializ", 2.5),
            ("expected required", 2.5), ("unknown field", 2.5), ("schema", 2.0), ("column", 0.6),
        ]),
        ("duplicate_records", [
            ("duplicate_record", 4.0), ("idempotency", 4.0), ("primary key collision", 4.0),
            ("duplicate records", 3.5), ("dedup", 3.0), ("unique constraint", 2.5),
            ("replay surge", 2.5), ("duplicate", 2.0),
        ]),
        ("missing_upstream_data", [
            ("upstream_partition_completeness", 4.0), ("missing upstream", 4.0),
            ("empty partition", 3.5), ("0 records received", 3.5), ("zero rows", 2.5),
            ("upstream feed", 2.5), ("sla missed", 2.0),
        ]),
        ("sql_transformation_error", [
            ("sql_job_failure", 4.0), ("division by zero", 4.0), ("fct_carrier_sla", 3.0),
            ("dbt", 2.5), ("sql execution error", 3.0), ("syntax error", 2.5),
            ("query failed", 2.0), ("sql", 1.2),
        ]),
        ("api_rate_limit", [
            ("http_429", 4.0), ("429", 3.0), ("rate limit", 3.5), ("ratelimit", 3.5),
            ("too many requests", 3.5), ("retry-after", 3.0), ("quota exceeded", 2.0), ("throttle", 0.8),
        ]),
        ("authentication_failure", [
            ("auth_401", 4.0), ("tls_handshake_failure", 4.0), ("x509", 4.0),
            ("jwks", 3.5), ("mtls", 3.5), ("certificate has expired", 3.5),
            ("401", 2.5), ("jwt", 3.0), ("signature verification", 3.0), ("certificate", 2.0), ("unauthorized", 2.0),
        ]),
        ("network_failure", [
            ("tcp_retransmit", 4.0), ("mtu", 3.5), ("deadline_exceeded", 3.5),
            ("socket reset", 3.0), ("packet", 2.5), ("tcp", 2.0), ("dns", 2.0),
        ]),
        ("infrastructure_degradation", [
            ("jvm_heap", 4.0), ("oomkill", 4.0), ("gc overhead", 3.5), ("cgroup limit", 3.0),
            ("oom", 3.0), ("heap", 2.5), ("memory", 1.5),
        ]),
        ("data_quality_anomaly", [
            ("null_ratio", 4.0), ("dq_null_threshold", 4.0), ("data quality", 3.5),
            ("unexpected null", 3.5), ("null surge", 3.0), ("postal_code", 2.0), ("completeness", 1.5),
        ]),
        ("gcp_service_degradation", [
            ("gcp_bq", 4.0), ("bigquery", 4.0), ("slot reservation", 4.0),
            ("bq_insert_latency", 4.0), ("gcp", 2.5), ("dataflow", 2.5), ("pubsub", 2.5),
        ]),
        ("application_dependency_failure", [
            ("db_pool_wait", 4.0), ("db_conn_pool", 4.0), ("hikaripool", 3.5),
            ("max_connections", 3.5), ("too many clients", 3.5), ("connection pool", 3.0),
            ("replica", 1.5),
        ]),
        ("data_pipeline_failure", [
            ("consumer_lag", 4.0), ("pipeline_backpressure", 4.0), ("backpressure", 3.5),
            ("batch_flush_size", 3.5), ("worker_threads", 3.0), ("kafka", 2.5), ("pipeline", 1.0),
        ]),
    ]

    scores: Dict[str, float] = {}
    for domain, kws in weighted_rules:
        s = 0.0
        for kw, weight in kws:
            if kw in metric_lower:
                s += weight * 1.35
            elif kw in text_lower:
                s += weight
        if s > 0:
            scores[domain] = round(s, 2)

    if not scores:
        return "unknown_failure_class"

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    # Detect genuine simultaneous multi-domain cascade when multiple unrelated high-confidence domains co-occur
    strong = [d for d, sc in ranked if sc >= 5.0]
    if len(strong) >= 2 and ("multiple concurrent" in blob or "simultaneous" in blob):
        return "multi_domain_cascade"
    return ranked[0][0]
