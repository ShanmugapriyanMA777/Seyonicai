"""Agent 09: Remediation Advisor (Advisory Only — Zero Execution Capability)."""

from typing import Any, Dict, List


_DOMAIN_ADVISORIES: Dict[str, Dict[str, Any]] = {
    "data_pipeline_failure": {
        "recommendation": "Restore worker concurrency and reduce batch flush buffer size in pipeline configuration via reviewed Git PR.",
        "expected_outcome": "Consumer lag drains back to baseline (<200 records) and buffer memory stabilizes.",
        "technical_risks": ["Temporary throughput dip during consumer group rebalance.", "Duplicate delivery risk if offset commit checkpoint lags."],
        "business_impact": "Eliminates lakehouse ingestion delay affecting downstream analytics freshness.",
        "prerequisites": ["Verify downstream lakehouse writer storage quota and health.", "Confirm consumer group checkpoint offsets before config PR merge."],
        "validation_procedure": ["Monitor consumer_lag_records for 15 minutes post-change.", "Confirm zero buffer timeout errors in OpenSearch logs."],
        "rollback_procedure": ["Revert pipeline configuration PR commit in Git and re-apply previous stable manifest through CI/CD."],
    },
    "schema_mismatch": {
        "recommendation": "Enforce backward-compatible schema registry contract (dual-write or alias legacy field) in producer or revert breaking producer rollout.",
        "expected_outcome": "Schema validation errors drop to 0% and ETL order ingestion resumes.",
        "technical_risks": ["Downstream warehouse models may require backfill for records quarantined in dead-letter topic."],
        "business_impact": "Restores revenue ledger and order mart synchronization.",
        "prerequisites": ["Inspect dead-letter queue volume.", "Coordinate schema contract version with upstream producer owners."],
        "validation_procedure": ["Verify schema_validation_error_rate_pct returns below 0.5%.", "Run read-only row count reconciliation on warehouse mart."],
        "rollback_procedure": ["Roll back producer release tag via standard CD pipeline if compatibility shim fails."],
    },
    "sql_transformation_error": {
        "recommendation": "Patch SQL model using NULLIF(..., 0) / SAFE_DIVIDE guard via code review and rerun failed transformation batch.",
        "expected_outcome": "Nightly transformation job completes with 0% SQL runtime failures.",
        "technical_risks": ["Division-by-zero guarded rows will emit NULL/0; downstream BI aggregations must handle NULLs."],
        "business_impact": "Restores executive SLA metrics freshness.",
        "prerequisites": ["Verify zero-row partition data completeness in upstream staging tables."],
        "validation_procedure": ["Run dbt test / dry-run on affected partition.", "Confirm sql_job_failure_rate_pct returns to 0%."],
        "rollback_procedure": ["Revert SQL model PR and restore prior materialized table snapshot."],
    },
    "api_rate_limit": {
        "recommendation": "Restore polling interval and implement exponential backoff with jitter respecting Retry-After headers.",
        "expected_outcome": "HTTP 429 responses subside and carrier tracking sync stabilizes within quota.",
        "technical_risks": ["Slightly higher tracking update latency (up to 60s) compared to aggressive polling."],
        "business_impact": "Prevents third-party API credential suspension and restores tracking webhooks.",
        "prerequisites": ["Confirm remaining daily API quota with carrier partner."],
        "validation_procedure": ["Confirm http_429_rate_per_min drops below 2/min for 20 minutes."],
        "rollback_procedure": ["Adjust rate limiter token-bucket config back via versioned config store."],
    },
    "authentication_failure": {
        "recommendation": "Refresh or reduce JWKS/certificate cache TTL and verify active signing/mTLS certificate chain validity.",
        "expected_outcome": "401/mTLS handshake rejections drop to baseline (<0.5%) across dependent services.",
        "technical_risks": ["Short cache TTL increases read load on JWKS/issuer endpoint."],
        "business_impact": "Restores authenticated API traffic across billing and profile services.",
        "prerequisites": ["Verify issuer public keyset or CA trust bundle contains active key ID / non-expired leaf cert."],
        "validation_procedure": ["Verify auth_401_rejection_rate_pct / tls_handshake_failure_rate_pct returns to <0.5%.", "Confirm trace spans return status OK."],
        "rollback_procedure": ["Pin dual-valid keyset or restore previous trusted CA bundle via secrets manager."],
    },
    "network_failure": {
        "recommendation": "Align node network policy MTU to VPC standard (1500) and verify cross-zone gRPC health checks.",
        "expected_outcome": "TCP retransmission rate and gRPC DEADLINE_EXCEEDED errors return to baseline.",
        "technical_risks": ["Brief socket reset on existing long-lived connections during CNI policy reload."],
        "business_impact": "Restores cross-zone service-to-service reliability.",
        "prerequisites": ["Confirm VPC subnet MTU specification before modifying Cilium policy."],
        "validation_procedure": ["Monitor tcp_retransmit_rate_pct < 0.3% across zones for 15 minutes."],
        "rollback_procedure": ["Restore previous CNI network policy revision from GitOps history."],
    },
    "infrastructure_degradation": {
        "recommendation": "Bound in-memory cache capacity (max_entries + TTL eviction) or roll back offending memory-leaking release.",
        "expected_outcome": "JVM/container heap utilization stabilizes under 70% without GC thrashing or OOMKills.",
        "technical_risks": ["Increased cache miss ratio toward Redis downstream if max_entries is set too low."],
        "business_impact": "Prevents cascading pod restarts and latency spikes.",
        "prerequisites": ["Check Redis cache headroom before bounding local pod cache."],
        "validation_procedure": ["Verify heap utilization < 75% and zero GC pause spikes over 30 minutes."],
        "rollback_procedure": ["Roll back container image tag via CD pipeline."],
    },
    "data_quality_anomaly": {
        "recommendation": "Correct upstream CDC transform field mapping so required attributes are preserved and quarantine affected batch.",
        "expected_outcome": "Null ratio drops below 5% SLA threshold and feature store integrity is restored.",
        "technical_risks": ["Downstream ML model predictions produced during window may require re-scoring."],
        "business_impact": "Protects fraud/scoring model accuracy from silent feature drift.",
        "prerequisites": ["Confirm CDC offset position and schema mapping configuration."],
        "validation_procedure": ["Run read-only data quality assertion check confirming null_ratio < 2%."],
        "rollback_procedure": ["Revert CDC connector transform configuration to prior revision."],
    },
    "application_dependency_failure": {
        "recommendation": "Right-size per-pod DB connection pool limits, introduce PgBouncer pooling, or tune replica count within DB max_connections.",
        "expected_outcome": "Connection pool wait time drops below 25ms and FATAL too many clients errors cease.",
        "technical_risks": ["Reducing per-pod pool size may queue burst traffic if HPA scales aggressively."],
        "business_impact": "Restores catalog search availability.",
        "prerequisites": ["Verify current postgres-catalog-replica max_connections and CPU headroom."],
        "validation_procedure": ["Confirm db_pool_wait_ms p95 < 30ms for 15 minutes."],
        "rollback_procedure": ["Restore previous replica HPA ceiling and connection pool configuration."],
    },
    "gcp_service_degradation": {
        "recommendation": "Throttle or isolate ad-hoc backfill job to a separate slot reservation so streaming ingestion retains guaranteed slots.",
        "expected_outcome": "Streaming insert latency returns to <150ms baseline.",
        "technical_risks": ["Backfill job completion time will extend proportionally to reduced slot allocation."],
        "business_impact": "Protects real-time clickstream SLA while allowing batch backfill to continue safely.",
        "prerequisites": ["Inspect GCP reservation quota capacity in read-only Billing/Admin console."],
        "validation_procedure": ["Verify bq_insert_latency_ms p95 < 200ms over 15 minutes."],
        "rollback_procedure": ["Restore prior slot assignment policy in GCP reservation console."],
    },
}


def generate_remediation_advisory(
    failure_domain: str,
    diagnosis: Dict[str, Any],
    severity: str,
    affected_services: List[str],
    confidence: Dict[str, Any],
) -> Dict[str, Any]:
    """Generate structured, non-executable remediation advisory for human review."""
    if diagnosis.get("status") == "INCONCLUSIVE":
        return {
            "recommendation": "HOLD: Gather missing logs, distributed traces, and dependency telemetry before taking operational action.",
            "expected_outcome": "Sufficient evidence to confirm or refute root cause without risky guesswork.",
            "technical_risks": ["Acting without verified root cause risks masking symptoms or inducing secondary outages."],
            "business_impact": "Prevents unsafe blind changes on production services.",
            "prerequisites": ["Verify observability agent health and log shipping pipelines."],
            "validation_procedure": ["Re-run SEYONEX investigation once missing telemetry sources are restored."],
            "rollback_procedure": ["No operational change recommended; no rollback needed."],
            "execution_mode": "ADVISORY_ONLY_NO_EXECUTION",
        }

    if diagnosis.get("status") == "FALSE_ALARM":
        return {
            "recommendation": "NO ACTION REQUIRED: Close alert as benign operational variance after standard observation.",
            "expected_outcome": "Zero unnecessary engineer intervention or disruption.",
            "technical_risks": ["Minimal; continue passive threshold monitoring."],
            "business_impact": "Reduces alert fatigue and preserves engineering focus.",
            "prerequisites": ["Confirm error budget and SLO burn rate remain nominal."],
            "validation_procedure": ["Observe metric over next 15-minute window."],
            "rollback_procedure": ["None required."],
            "execution_mode": "ADVISORY_ONLY_NO_EXECUTION",
        }

    template = _DOMAIN_ADVISORIES.get(
        failure_domain,
        {
            "recommendation": f"Perform targeted read-only inspection of recent changes and dependency health on {', '.join(affected_services)}, then apply scoped rollback or fix via standard change control.",
            "expected_outcome": "Service metrics return to historical baseline with verified trace stability.",
            "technical_risks": ["Unfamiliar failure class requires staged rollout and canary verification."],
            "business_impact": f"Mitigates {severity}-severity degradation across {', '.join(affected_services)}.",
            "prerequisites": ["Peer SRE review of cited evidence records.", "Verify backup/snapshot state."],
            "validation_procedure": ["Monitor primary SLI metrics and error logs for 20 minutes post-change."],
            "rollback_procedure": ["Revert any approved change via standard GitOps/CD rollback workflow."],
        },
    )
    return {
        **template,
        "severity": severity,
        "confidence_classification": confidence.get("classification", "MODERATE"),
        "execution_mode": "ADVISORY_ONLY_NO_EXECUTION",
    }
