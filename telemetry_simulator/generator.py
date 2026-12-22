"""Reusable synthetic telemetry and incident scenario generator.

All generated records are explicitly tagged is_simulated=True and [SIMULATED].
Ground truth is stored separately from agent-visible telemetry so the investigation
engine cannot cheat or rely on predefined answers.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import math
import random
import uuid

from sqlalchemy.orm import Session

from backend.database.models import (
    DataSource,
    DependencyRelationship,
    MonitoredService,
    TelemetryEvent,
)


@dataclass
class ScenarioDefinition:
    scenario_key: str
    title: str
    failure_domain: str
    primary_service: str
    upstream_services: List[str]
    downstream_services: List[str]
    metric_name: str
    baseline_mean: float
    baseline_std: float
    anomaly_peak: float
    severity: str
    is_genuine_incident: bool
    change_event_type: str  # config_change | deployment | none
    change_summary: str
    error_log_message: str
    error_code: str
    trace_error_span: str
    contradictory_note: Optional[str] = None
    insufficient_evidence: bool = False
    ground_truth_cause: str = ""
    ground_truth_keywords: List[str] = field(default_factory=list)
    is_unseen_eval: bool = False


STANDARD_SCENARIOS: List[ScenarioDefinition] = [
    ScenarioDefinition(
        scenario_key="data_pipeline_backpressure",
        title="Kafka-to-Lakehouse Ingestion Lag Spike",
        failure_domain="data_pipeline_failure",
        primary_service="ingest-stream-worker",
        upstream_services=["edge-event-collector", "kafka-broker-cluster"],
        downstream_services=["lakehouse-bronze-writer", "analytics-aggregator"],
        metric_name="consumer_lag_records",
        baseline_mean=120.0,
        baseline_std=18.0,
        anomaly_peak=18450.0,
        severity="HIGH",
        is_genuine_incident=True,
        change_event_type="config_change",
        change_summary="Updated batch_flush_size from 500 to 50000 and reduced worker_threads from 16 to 4 in pipeline.yaml",
        error_log_message="Consumer poll timeout exceeded; buffer memory exhausted waiting for lakehouse-bronze-writer flush ack",
        error_code="PIPELINE_BACKPRESSURE_TIMEOUT",
        trace_error_span="lakehouse-bronze-writer.parquet_commit",
        ground_truth_cause="Configuration change reducing worker_threads to 4 and inflating batch_flush_size caused ingestion backpressure and buffer exhaustion.",
        ground_truth_keywords=["batch_flush_size", "worker_threads", "backpressure", "config"],
    ),
    ScenarioDefinition(
        scenario_key="schema_contract_mismatch",
        title="Upstream Order Event Schema Evolution Breakage",
        failure_domain="schema_mismatch",
        primary_service="order-etl-validator",
        upstream_services=["checkout-order-producer"],
        downstream_services=["warehouse-orders-mart", "revenue-ledger-sync"],
        metric_name="schema_validation_error_rate_pct",
        baseline_mean=0.2,
        baseline_std=0.08,
        anomaly_peak=47.8,
        severity="CRITICAL",
        is_genuine_incident=True,
        change_event_type="deployment",
        change_summary="checkout-order-producer deployed v4.18.0 renaming field total_amount_cents (INT64) to gross_total (STRING)",
        error_log_message="Data contract violation: expected required INT64 field 'total_amount_cents' missing; received unexpected string 'gross_total'",
        error_code="SCHEMA_CONTRACT_VIOLATION_422",
        trace_error_span="order-etl-validator.avro_deserializer",
        ground_truth_cause="Producer deployment v4.18.0 introduced a breaking schema change renaming total_amount_cents to string gross_total without contract versioning.",
        ground_truth_keywords=["schema", "total_amount_cents", "gross_total", "deployment"],
    ),
    ScenarioDefinition(
        scenario_key="sql_transform_overflow",
        title="Nightly dbt SQL Warehouse Transformation Failure",
        failure_domain="sql_transformation_error",
        primary_service="dbt-mart-transformer",
        upstream_services=["raw-shipment-stage", "currency-fx-table"],
        downstream_services=["executive-kpi-dashboard"],
        metric_name="sql_job_failure_rate_pct",
        baseline_mean=0.0,
        baseline_std=0.05,
        anomaly_peak=100.0,
        severity="HIGH",
        is_genuine_incident=True,
        change_event_type="deployment",
        change_summary="Merged SQL model PR #842 adding unguarded division by active_carrier_count in fct_carrier_sla.sql",
        error_log_message="SQL Execution Error: division by zero in fct_carrier_sla.sql at line 64; zero-count partition detected for region APAC-03",
        error_code="SQL_DIVISION_BY_ZERO",
        trace_error_span="warehouse-sql-engine.execute_merge",
        ground_truth_cause="Deployed SQL transformation PR #842 performed unguarded division by active_carrier_count on a zero-row region partition.",
        ground_truth_keywords=["division by zero", "sql", "fct_carrier_sla", "deployment"],
    ),
    ScenarioDefinition(
        scenario_key="api_rate_limit_exhaustion",
        title="Third-Party Carrier Webhook API Rate Limit Storm",
        failure_domain="api_rate_limit",
        primary_service="carrier-sync-gateway",
        upstream_services=["dispatch-scheduler"],
        downstream_services=["external-carrier-api", "tracking-cache"],
        metric_name="http_429_rate_per_min",
        baseline_mean=1.5,
        baseline_std=0.7,
        anomaly_peak=940.0,
        severity="HIGH",
        is_genuine_incident=True,
        change_event_type="config_change",
        change_summary="Polling interval tightened from 60s to 2s without exponential backoff jitter in dispatch-scheduler",
        error_log_message="HTTP 429 Too Many Requests from external-carrier-api; X-RateLimit-Remaining=0 Retry-After=45s",
        error_code="HTTP_429_QUOTA_EXCEEDED",
        trace_error_span="carrier-sync-gateway.http_post_track",
        ground_truth_cause="Polling frequency increase to 2s without backoff triggered HTTP 429 quota exhaustion on external-carrier-api.",
        ground_truth_keywords=["429", "rate limit", "polling", "quota"],
    ),
    ScenarioDefinition(
        scenario_key="auth_jwks_expiry",
        title="Service-to-Service Token Signature Validation Failure",
        failure_domain="authentication_failure",
        primary_service="identity-token-verifier",
        upstream_services=["api-edge-proxy", "iam-jwks-issuer"],
        downstream_services=["billing-ledger-api", "customer-profile-api"],
        metric_name="auth_401_rejection_rate_pct",
        baseline_mean=0.4,
        baseline_std=0.15,
        anomaly_peak=78.5,
        severity="CRITICAL",
        is_genuine_incident=True,
        change_event_type="config_change",
        change_summary="Rotated signing key kid=key-2026-12 in iam-jwks-issuer while verifier JWKS cache TTL remained pinned at 86400s",
        error_log_message="JWT signature verification failed: unknown key id 'key-2026-12' not present in cached JWKS keyset",
        error_code="AUTH_JWKS_KID_MISMATCH",
        trace_error_span="identity-token-verifier.verify_rs256",
        ground_truth_cause="Signing key rotation combined with stale 24h JWKS cache TTL caused RS256 signature verification rejections.",
        ground_truth_keywords=["jwks", "key-2026-12", "signature", "rotation", "401"],
    ),
    ScenarioDefinition(
        scenario_key="network_packet_loss",
        title="Cross-Zone Mesh DNS & Packet Drop Degradation",
        failure_domain="network_failure",
        primary_service="mesh-ingress-router",
        upstream_services=["public-load-balancer"],
        downstream_services=["inventory-grpc-svc", "pricing-grpc-svc"],
        metric_name="tcp_retransmit_rate_pct",
        baseline_mean=0.12,
        baseline_std=0.04,
        anomaly_peak=19.4,
        severity="HIGH",
        is_genuine_incident=True,
        change_event_type="config_change",
        change_summary="Applied Cilium network policy MTU override 9001 on zone-b nodes mismatched with VPC 1500 MTU",
        error_log_message="gRPC DEADLINE_EXCEEDED and TCP socket reset by peer on cross-zone packets >1500B; MTU blackhole suspected",
        error_code="NET_MTU_PACKET_DROP",
        trace_error_span="mesh-ingress-router.grpc_forward",
        ground_truth_cause="Network policy MTU mismatch (9001 vs VPC 1500) caused fragmented packet drops and TCP retransmissions.",
        ground_truth_keywords=["mtu", "packet", "tcp", "network", "retransmit"],
    ),
    ScenarioDefinition(
        scenario_key="infra_memory_leak_oom",
        title="Stream Enrichment Pod Memory Pressure & GC Thrash",
        failure_domain="infrastructure_degradation",
        primary_service="geo-enrichment-pod",
        upstream_services=["telemetry-router"],
        downstream_services=["redis-geo-cache"],
        metric_name="jvm_heap_utilization_pct",
        baseline_mean=54.0,
        baseline_std=4.5,
        anomaly_peak=98.7,
        severity="HIGH",
        is_genuine_incident=True,
        change_event_type="deployment",
        change_summary="Deployed v2.9.1 enabling unbounded in-memory LRU geofence cache without max_entries cap",
        error_log_message="GC overhead limit exceeded; container RSS at 3.94GiB / 4.00GiB cgroup limit; OOMKill imminent",
        error_code="INFRA_OOM_HEAP_EXHAUSTION",
        trace_error_span="geo-enrichment-pod.lookup_polygon",
        ground_truth_cause="Release v2.9.1 introduced an unbounded in-memory geofence cache causing heap exhaustion and GC thrashing.",
        ground_truth_keywords=["heap", "oom", "memory", "unbounded", "cache"],
    ),
    ScenarioDefinition(
        scenario_key="data_quality_null_spike",
        title="Silent Null Surge in Customer Feature Store",
        failure_domain="data_quality_anomaly",
        primary_service="feature-store-publisher",
        upstream_services=["crm-cdc-connector"],
        downstream_services=["fraud-scoring-model"],
        metric_name="null_ratio_postal_code_pct",
        baseline_mean=0.8,
        baseline_std=0.25,
        anomaly_peak=64.2,
        severity="MEDIUM",
        is_genuine_incident=True,
        change_event_type="config_change",
        change_summary="crm-cdc-connector switched Debezium decimal/string masking transform dropping postal_code column",
        error_log_message="Data quality assertion warning: null_ratio(postal_code)=64.2% exceeds 5.0% threshold; downstream model drift detected",
        error_code="DQ_NULL_THRESHOLD_BREACH",
        trace_error_span="feature-store-publisher.validate_batch",
        ground_truth_cause="CDC masking transform misconfiguration stripped postal_code values upstream, spiking null ratio to 64.2%.",
        ground_truth_keywords=["null", "postal_code", "cdc", "data quality"],
    ),
    ScenarioDefinition(
        scenario_key="app_dependency_pool_exhaustion",
        title="Downstream Read Replica Connection Pool Starvation",
        failure_domain="application_dependency_failure",
        primary_service="catalog-search-api",
        upstream_services=["storefront-bff"],
        downstream_services=["postgres-catalog-replica"],
        metric_name="db_pool_wait_ms",
        baseline_mean=14.0,
        baseline_std=3.5,
        anomaly_peak=4850.0,
        severity="CRITICAL",
        is_genuine_incident=True,
        change_event_type="config_change",
        change_summary="Increased catalog-search-api replica count from 4 to 24 without raising postgres-catalog-replica max_connections (100)",
        error_log_message="HikariPool-1 Connection is not available, request timed out after 4500ms; FATAL: sorry, too many clients already",
        error_code="DB_CONN_POOL_EXHAUSTED",
        trace_error_span="catalog-search-api.pg_query_items",
        ground_truth_cause="Horizontal scaling to 24 pods exhausted postgres-catalog-replica max_connections limit of 100.",
        ground_truth_keywords=["connection", "max_connections", "pool", "replica"],
    ),
]

# Completely unseen scenarios with different service names, failure dynamics, false-alarm & inconclusive cases
UNSEEN_EVALUATION_SCENARIOS: List[ScenarioDefinition] = [
    ScenarioDefinition(
        scenario_key="unseen_tls_cert_expiry",
        title="Internal Telemetry Relay mTLS Certificate Expiration",
        failure_domain="authentication_failure",
        primary_service="quantum-relay-hub",
        upstream_services=["edge-sensor-fleet"],
        downstream_services=["vault-metrics-sink"],
        metric_name="tls_handshake_failure_rate_pct",
        baseline_mean=0.05,
        baseline_std=0.02,
        anomaly_peak=99.1,
        severity="CRITICAL",
        is_genuine_incident=True,
        change_event_type="none",
        change_summary="No recent config changes; leaf certificate CN=quantum-relay-hub.internal expired at 2026-12-22T09:00:00Z",
        error_log_message="x509: certificate has expired or is not yet valid during mTLS handshake with edge-sensor-fleet",
        error_code="TLS_X509_EXPIRED",
        trace_error_span="quantum-relay-hub.mtls_accept",
        ground_truth_cause="Leaf mTLS certificate on quantum-relay-hub expired without automated renewal.",
        ground_truth_keywords=["x509", "certificate", "expired", "mtls"],
        is_unseen_eval=True,
    ),
    ScenarioDefinition(
        scenario_key="unseen_gcp_quota_throttle",
        title="GCP BigQuery Streaming Insert Slot Contention",
        failure_domain="gcp_service_degradation",
        primary_service="atlas-bq-streamer",
        upstream_services=["clickstream-normalizer"],
        downstream_services=["gcp-bigquery-warehouse"],
        metric_name="bq_insert_latency_ms",
        baseline_mean=85.0,
        baseline_std=12.0,
        anomaly_peak=9200.0,
        severity="HIGH",
        is_genuine_incident=True,
        change_event_type="config_change",
        change_summary="Ad-hoc backfill job reserved 1800 of 2000 BigQuery flat-rate slots in shared GCP project reservation",
        error_log_message="GCP BigQuery quotaExceeded: Exceeded concurrent slot reservation allocation; streaming write throttled",
        error_code="GCP_BQ_SLOT_CONTENTION",
        trace_error_span="atlas-bq-streamer.storage_write_append",
        ground_truth_cause="Concurrent backfill job consumed 90% of shared GCP BigQuery slot reservation, throttling streaming writes.",
        ground_truth_keywords=["slot", "bigquery", "quota", "reservation"],
        is_unseen_eval=True,
    ),
    ScenarioDefinition(
        scenario_key="unseen_false_alarm_benign_burst",
        title="Scheduled Weekly Snapshot Read Latency Micro-Burst",
        failure_domain="benign_operational_variance",
        primary_service="archive-snapshot-reader",
        upstream_services=["backup-cron-trigger"],
        downstream_services=["cold-object-store"],
        metric_name="read_latency_p95_ms",
        baseline_mean=110.0,
        baseline_std=15.0,
        anomaly_peak=132.0,
        severity="LOW",
        is_genuine_incident=False,
        change_event_type="none",
        change_summary="Routine scheduled weekly archive verification checksum",
        error_log_message="INFO: Scheduled archive verification completed with 0 errors and 100% checksum match",
        error_code="NONE_HEALTHY",
        trace_error_span="archive-snapshot-reader.verify_ok",
        ground_truth_cause="False alarm: normal bounded variance during scheduled backup verification.",
        ground_truth_keywords=["false alarm", "benign", "normal"],
        is_unseen_eval=True,
    ),
    ScenarioDefinition(
        scenario_key="unseen_inconclusive_missing_logs",
        title="Unclassified Intermittent Latency Anomaly (Missing Downstream Telemetry)",
        failure_domain="unknown_failure_class",
        primary_service="nebula-compute-node",
        upstream_services=[],
        downstream_services=[],
        metric_name="p99_compute_latency_ms",
        baseline_mean=42.0,
        baseline_std=5.0,
        anomaly_peak=310.0,
        severity="MEDIUM",
        is_genuine_incident=True,
        change_event_type="none",
        change_summary="",
        error_log_message="",
        error_code="",
        trace_error_span="",
        insufficient_evidence=True,
        ground_truth_cause="INCONCLUSIVE due to missing logs, traces, config, and dependency telemetry.",
        ground_truth_keywords=["inconclusive", "missing"],
        is_unseen_eval=True,
    ),
]


def _seed_service_if_missing(db: Session, service_name: str, domain: str, data_source_id: Optional[int]) -> None:
    exists = db.query(MonitoredService).filter(MonitoredService.service_name == service_name).first()
    if not exists:
        db.add(
            MonitoredService(
                service_name=service_name,
                domain=domain,
                tier="tier-1",
                owner_team="platform-sre",
                data_source_id=data_source_id,
                is_simulated=True,
                health_status="HEALTHY",
                metadata_json={"origin": "[SIMULATED]"},
            )
        )


def materialize_scenario_telemetry(
    db: Session,
    scenario: ScenarioDefinition,
    seed: int = 42,
    anchor_time: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Generate baseline + abnormal telemetry, dependencies, and return the trigger signal (NO ground truth!)."""
    rng = random.Random(seed)
    now = anchor_time or datetime.now(timezone.utc)
    sim_ds = db.query(DataSource).filter(DataSource.source_type == "simulator").first()
    ds_id = sim_ds.id if sim_ds else None

    all_services = [scenario.primary_service] + scenario.upstream_services + scenario.downstream_services
    for svc in all_services:
        _seed_service_if_missing(db, svc, scenario.failure_domain, ds_id)

    # Clear prior simulated dependency edges for primary service to keep topology clean
    for up in scenario.upstream_services:
        existing = (
            db.query(DependencyRelationship)
            .filter(
                DependencyRelationship.upstream_service == up,
                DependencyRelationship.downstream_service == scenario.primary_service,
            )
            .first()
        )
        if not existing:
            db.add(
                DependencyRelationship(
                    relationship_id=f"DEP-{uuid.uuid4().hex[:10].upper()}",
                    upstream_service=up,
                    downstream_service=scenario.primary_service,
                    relationship_type="feeds_into",
                    confidence_type="CONFIRMED",
                    latency_impact_ms=round(rng.uniform(4.0, 22.0), 2),
                )
            )
    for down in scenario.downstream_services:
        existing = (
            db.query(DependencyRelationship)
            .filter(
                DependencyRelationship.upstream_service == scenario.primary_service,
                DependencyRelationship.downstream_service == down,
            )
            .first()
        )
        if not existing:
            db.add(
                DependencyRelationship(
                    relationship_id=f"DEP-{uuid.uuid4().hex[:10].upper()}",
                    upstream_service=scenario.primary_service,
                    downstream_service=down,
                    relationship_type="depends_on",
                    confidence_type="CONFIRMED",
                    latency_impact_ms=round(rng.uniform(12.0, 65.0), 2),
                )
            )

    events: List[TelemetryEvent] = []
    # 1. Baseline 24 normal points (T-30m to T-6m)
    for i in range(24):
        ts = now - timedelta(minutes=30 - i)
        val = max(0.0, scenario.baseline_mean + rng.gauss(0, scenario.baseline_std))
        events.append(
            TelemetryEvent(
                event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                service_name=scenario.primary_service,
                data_source_id=ds_id,
                event_type="metric",
                severity="INFO",
                timestamp=ts,
                is_simulated=True,
                payload_json={
                    "metric_name": scenario.metric_name,
                    "value": round(val, 3),
                    "baseline_mean": scenario.baseline_mean,
                    "unit": "ms" if "ms" in scenario.metric_name else "count_or_pct",
                    "label": "[SIMULATED]",
                },
                retention_expires_at=now + timedelta(days=90),
            )
        )

    if not scenario.insufficient_evidence:
        # 2. Preceding change event at T-5m (config_change or deployment)
        if scenario.change_event_type in {"config_change", "deployment"} and scenario.change_summary:
            events.append(
                TelemetryEvent(
                    event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                    service_name=scenario.primary_service,
                    data_source_id=ds_id,
                    event_type=scenario.change_event_type,
                    severity="WARN",
                    timestamp=now - timedelta(minutes=5),
                    is_simulated=True,
                    payload_json={
                        "change_type": scenario.change_event_type,
                        "summary": scenario.change_summary,
                        "actor": "ci-cd-readonly-metadata",
                        "commit_ref": f"sha-{uuid.uuid4().hex[:7]}",
                        "label": "[SIMULATED]",
                    },
                    retention_expires_at=now + timedelta(days=90),
                )
            )

        # 3. Abnormal metric ramp T-4m to T
        for step_idx, offset_min in enumerate([4, 3, 2, 1, 0]):
            factor = 0.25 + 0.75 * (step_idx / 4.0)
            val = scenario.baseline_mean + (scenario.anomaly_peak - scenario.baseline_mean) * factor
            events.append(
                TelemetryEvent(
                    event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                    service_name=scenario.primary_service,
                    data_source_id=ds_id,
                    event_type="metric",
                    severity="CRITICAL" if scenario.is_genuine_incident and offset_min <= 1 else "WARN",
                    timestamp=now - timedelta(minutes=offset_min),
                    is_simulated=True,
                    payload_json={
                        "metric_name": scenario.metric_name,
                        "value": round(val, 3),
                        "baseline_mean": scenario.baseline_mean,
                        "label": "[SIMULATED]",
                    },
                    retention_expires_at=now + timedelta(days=90),
                )
            )

        # 4. Error logs and distributed traces
        if scenario.error_log_message:
            for offset_sec in [180, 90, 25]:
                events.append(
                    TelemetryEvent(
                        event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                        service_name=scenario.primary_service,
                        data_source_id=ds_id,
                        event_type="log",
                        severity="ERROR" if scenario.is_genuine_incident else "INFO",
                        timestamp=now - timedelta(seconds=offset_sec),
                        is_simulated=True,
                        payload_json={
                            "error_code": scenario.error_code,
                            "message": scenario.error_log_message,
                            "host": f"{scenario.primary_service}-pod-0{(offset_sec % 3) + 1}",
                            "label": "[SIMULATED]",
                        },
                        retention_expires_at=now + timedelta(days=90),
                    )
                )

        if scenario.trace_error_span:
            events.append(
                TelemetryEvent(
                    event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                    service_name=scenario.primary_service,
                    data_source_id=ds_id,
                    event_type="trace",
                    severity="ERROR" if scenario.is_genuine_incident else "INFO",
                    timestamp=now - timedelta(seconds=45),
                    is_simulated=True,
                    payload_json={
                        "trace_id": f"tr-{uuid.uuid4().hex[:16]}",
                        "span_name": scenario.trace_error_span,
                        "status_code": "ERROR" if scenario.is_genuine_incident else "OK",
                        "duration_ms": round(abs(scenario.anomaly_peak) if "ms" in scenario.metric_name else 1840.0, 2),
                        "downstream_target": scenario.downstream_services[0] if scenario.downstream_services else None,
                        "label": "[SIMULATED]",
                    },
                    retention_expires_at=now + timedelta(days=90),
                )
            )
    else:
        # Only a single spike metric with no logs/traces/config to test INCONCLUSIVE handling
        events.append(
            TelemetryEvent(
                event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
                service_name=scenario.primary_service,
                data_source_id=ds_id,
                event_type="metric",
                severity="WARN",
                timestamp=now,
                is_simulated=True,
                payload_json={
                    "metric_name": scenario.metric_name,
                    "value": round(scenario.anomaly_peak, 3),
                    "baseline_mean": scenario.baseline_mean,
                    "label": "[SIMULATED]",
                },
                retention_expires_at=now + timedelta(days=90),
            )
        )

    db.add_all(events)
    db.flush()

    # Return ONLY the observable signal (no ground truth or scenario_key cheat!)
    return {
        "signal_id": f"SIG-{uuid.uuid4().hex[:10].upper()}",
        "title": scenario.title,
        "service_name": scenario.primary_service,
        "metric_name": scenario.metric_name,
        "observed_value": scenario.anomaly_peak,
        "baseline_mean": scenario.baseline_mean,
        "timestamp": now.isoformat(),
        "source": "Synthetic Telemetry Simulator [SIMULATED]",
        "is_simulated": True,
        "raw_message": scenario.error_log_message or f"Anomalous {scenario.metric_name} observed at {scenario.anomaly_peak}",
    }
