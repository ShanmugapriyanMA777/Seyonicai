"""Agent 09: Remediation Advisor (Advisory Only — Zero Execution Capability)."""

from typing import Any, Dict, List


_DOMAIN_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "data_pipeline_failure": {
        "recommended_action": "Restore worker concurrency and tune batch flush buffer size in pipeline configuration via reviewed Git PR.",
        "technical_explanation": "Increasing consumer threads and bounding flush size relieves Kafka partition backpressure and prevents worker buffer exhaustion.",
        "expected_impact": ["Consumer lag drains back to baseline (<200 records)", "Worker memory stabilizes below 70%"],
        "business_impact": "Eliminates lakehouse ingestion delay affecting downstream analytics freshness.",
        "preconditions": ["Verify downstream lakehouse writer storage quota and health.", "Confirm consumer group checkpoint offsets before config PR merge."],
        "potential_risks": ["Temporary throughput dip during consumer group rebalance.", "Duplicate delivery risk if offset commit checkpoint lags."],
        "risk_severity": "MEDIUM",
        "validation_plan": ["Monitor consumer_lag_records for 15 minutes post-change.", "Confirm zero buffer timeout errors in OpenSearch logs."],
        "success_criteria": ["consumer_lag_records < 200 for 15 consecutive minutes", "0 PIPELINE_BACKPRESSURE_TIMEOUT log errors"],
        "rollback_plan": ["Revert pipeline configuration PR commit in Git and re-apply previous stable manifest through CI/CD."],
        "rollback_triggers": ["consumer_lag_records continues growing > 5 minutes post-apply", "OOM or worker crash loop begins"],
        "alternative_options": [
            {"option": "Scale consumer replicas horizontally within cluster quota", "pros": "No config change to flush size", "cons": "Higher pod memory footprint"},
            {"option": "Pause non-critical backfill topics temporarily", "pros": "Immediate buffer relief", "cons": "Delays backfill SLA"},
        ],
    },
    "schema_mismatch": {
        "recommended_action": "Review the verified upstream schema change and update the downstream transformation / contract mapping via reviewed Git PR (or add schema alias).",
        "technical_explanation": "Downstream ETL transformation continues referencing a renamed or incompatible field absent from the current upstream schema contract.",
        "expected_impact": ["Schema validation failures drop to 0%", "ETL pipeline and warehouse sync resume normally"],
        "business_impact": "Restores downstream warehouse mart and revenue/customer analytics freshness.",
        "preconditions": ["Inspect dead-letter queue volume for quarantined records.", "Coordinate contract version compatibility with upstream model owners."],
        "potential_risks": ["Downstream warehouse models may require backfill for records quarantined during outage.", "Downstream dashboards may cache stale schema fields until refreshed."],
        "risk_severity": "HIGH",
        "validation_plan": ["Run dry-run schema validation against staging sample payloads.", "Verify schema_validation_error_rate_pct returns below 0.5%.", "Run read-only row count reconciliation on warehouse mart."],
        "success_criteria": ["schema_validation_error_rate_pct < 0.5% for 15 minutes", "0 SCHEMA_CONTRACT_VIOLATION errors in logs", "Warehouse row count matches upstream count"],
        "rollback_plan": ["Roll back producer schema release tag or revert downstream transform PR via standard CD/GitOps workflow if compatibility shim fails."],
        "rollback_triggers": ["Validation error rate remains > 1% after update", "New downstream NULL spikes appear in dependent warehouse tables"],
        "alternative_options": [
            {"option": "Add backward-compatible field alias / dual-write in upstream producer", "pros": "Protects all downstream consumers simultaneously", "cons": "Requires upstream team coordination"},
            {"option": "Revert upstream schema deployment temporarily", "pros": "Fastest restoration if no consumers migrated yet", "cons": "Delays upstream feature rollout"},
        ],
    },
    "sql_transformation_error": {
        "recommended_action": "Patch SQL transformation using NULLIF(..., 0) / SAFE_DIVIDE guard via code review and rerun affected partition.",
        "technical_explanation": "Zero-count partitions trigger runtime division-by-zero exceptions when denominator fields are unguarded.",
        "expected_impact": ["Nightly SQL transformation completes cleanly", "Executive KPI dashboards reflect current data"],
        "business_impact": "Restores executive SLA metrics freshness without manual table patching.",
        "preconditions": ["Verify zero-row partition state in upstream staging tables via read-only SELECT."],
        "potential_risks": ["Division-by-zero guarded rows emit NULL/0; downstream BI aggregations must handle NULLs safely."],
        "risk_severity": "MEDIUM",
        "validation_plan": ["Run dbt test / dry-run on affected partition.", "Confirm sql_job_failure_rate_pct returns to 0%."],
        "success_criteria": ["dbt test passes 100%", "sql_job_failure_rate_pct == 0%"],
        "rollback_plan": ["Revert SQL model PR and restore prior materialized snapshot via warehouse time-travel."],
        "rollback_triggers": ["Row count discrepancy > 5% vs historical baseline", "Downstream BI KPI NaN errors"],
        "alternative_options": [
            {"option": "Filter empty partitions prior to division step", "pros": "Avoids NULL emission", "cons": "Omits zero-activity regions from report"},
        ],
    },
    "duplicate_records": {
        "recommended_action": "Enforce deterministic deduplication key (idempotency_key + event_timestamp) in stream consumer and replay clean window.",
        "technical_explanation": "At-least-once broker replay without idempotent merge keys creates duplicate records and unique-constraint failures downstream.",
        "expected_impact": ["Duplicate record rate drops to 0%", "Aggregate metrics accuracy restored"],
        "business_impact": "Prevents double-counting in financial ledger and order analytics.",
        "preconditions": ["Confirm broker consumer offset reset watermark and dedup staging table window."],
        "potential_risks": ["Deduplication merge window increases temporary memory/CPU usage on ETL job."],
        "risk_severity": "HIGH",
        "validation_plan": ["Run read-only COUNT(*) vs COUNT(DISTINCT idempotency_key) audit query.", "Verify duplicate_record_rate_pct < 0.1%."],
        "success_criteria": ["Duplicate ratio < 0.1%", "Zero unique constraint violations in warehouse"],
        "rollback_plan": ["Revert consumer merge config PR and restore pre-replay warehouse partition snapshot."],
        "rollback_triggers": ["Valid unique records accidentally dropped", "Consumer lag exceeds 5x baseline"],
        "alternative_options": [
            {"option": "Perform SQL MERGE deduplication in warehouse staging layer", "pros": "Zero change to streaming consumer", "cons": "Higher warehouse compute cost"},
        ],
    },
    "missing_upstream_data": {
        "recommended_action": "Hold downstream batch dependent reports, coordinate upstream feed backfill, and add freshness SLA circuit-breaker.",
        "technical_explanation": "Upstream producer delivered zero rows for the scheduled partition, starving downstream ETL aggregations.",
        "expected_impact": ["Prevents publishing partial/empty metrics", "Resumes clean ETL run once upstream partition lands"],
        "business_impact": "Protects executive & customer dashboards from silent zero-value reporting.",
        "preconditions": ["Verify upstream S3/GCS bucket or source table partition completeness via read-only inspection."],
        "potential_risks": ["Downstream SLA refresh delayed until upstream backfill completes."],
        "risk_severity": "MEDIUM",
        "validation_plan": ["Verify upstream partition row count > minimum SLA threshold.", "Trigger dry-run downstream check."],
        "success_criteria": ["Upstream row count >= 80% of 7-day rolling mean", "Freshness lag < SLA window"],
        "rollback_plan": ["Retain previous valid materialized dashboard snapshot until upstream feed recovers."],
        "rollback_triggers": ["Partial partition causes skewed aggregates"],
        "alternative_options": [
            {"option": "Serve prior partition snapshot with staleness banner", "pros": "Maintains dashboard availability", "cons": "Data delayed by 1 cycle"},
        ],
    },
    "api_rate_limit": {
        "recommended_action": "Restore polling interval and implement exponential backoff with jitter respecting Retry-After headers.",
        "technical_explanation": "Aggressive polling burst exceeded external partner quota ceiling, triggering HTTP 429 throttling.",
        "expected_impact": ["HTTP 429 responses subside", "Carrier tracking sync stabilizes within quota"],
        "business_impact": "Prevents third-party API key suspension and restores tracking webhooks.",
        "preconditions": ["Confirm remaining daily API quota with partner portal."],
        "potential_risks": ["Slightly higher tracking update latency (up to 60s) vs tight polling."],
        "risk_severity": "MEDIUM",
        "validation_plan": ["Monitor http_429_rate_per_min for 20 minutes post-change."],
        "success_criteria": ["http_429_rate_per_min < 2/min", "Error trace rate < 0.5%"],
        "rollback_plan": ["Adjust rate limiter token-bucket configuration back via versioned config store."],
        "rollback_triggers": ["Queue backlog grows past 30-minute SLA"],
        "alternative_options": [
            {"option": "Switch to webhook push events where partner supports it", "pros": "Eliminates polling quota burn", "cons": "Requires integration change"},
        ],
    },
    "authentication_failure": {
        "recommended_action": "Rotate/renew expired credential or certificate bundle and align JWKS/trust cache TTL via secrets manager.",
        "technical_explanation": "Stale JWKS cache or expired mTLS leaf certificate prevents cryptographic token/handshake validation.",
        "expected_impact": ["401/mTLS rejections drop below 0.5%", "Authenticated service traffic recovers"],
        "business_impact": "Restores secure service-to-service communication across billing and profile APIs.",
        "preconditions": ["Verify issuer public keyset / CA trust chain validity via read-only inspection."],
        "potential_risks": ["Shorter cache TTL slightly increases read traffic to JWKS/issuer endpoint."],
        "risk_severity": "HIGH",
        "validation_plan": ["Verify auth_401_rejection_rate_pct / tls_handshake_failure_rate_pct < 0.5%.", "Confirm trace spans return status OK."],
        "success_criteria": ["Rejection rate < 0.5% over 15 minutes", "100% healthy mTLS/JWT trace spans"],
        "rollback_plan": ["Pin dual-valid keyset or restore previous trusted CA bundle via secrets manager."],
        "rollback_triggers": ["Legitimate signed tokens begin failing validation"],
        "alternative_options": [
            {"option": "Deploy dual-key overlap window before rotating signing keys", "pros": "Zero downtime across cached verifiers", "cons": "Requires key rollover window"},
        ],
    },
    "network_failure": {
        "recommended_action": "Align node network policy MTU to VPC standard (1500) and verify cross-zone gRPC health checks.",
        "technical_explanation": "MTU mismatch (9001 vs 1500) drops oversized cross-zone frames, driving TCP retransmissions and gRPC deadlines.",
        "expected_impact": ["TCP retransmission rate < 0.3%", "gRPC DEADLINE_EXCEEDED errors cease"],
        "business_impact": "Restores cross-zone microservice reliability.",
        "preconditions": ["Confirm VPC subnet MTU specification before editing CNI policy."],
        "potential_risks": ["Brief socket reset on existing long-lived connections during CNI policy reload."],
        "risk_severity": "HIGH",
        "validation_plan": ["Monitor tcp_retransmit_rate_pct < 0.3% across zones for 15 minutes."],
        "success_criteria": ["tcp_retransmit_rate_pct < 0.3%", "0 gRPC DEADLINE_EXCEEDED errors"],
        "rollback_plan": ["Restore previous CNI network policy revision from GitOps history."],
        "rollback_triggers": ["Cross-zone packet loss rises above baseline"],
        "alternative_options": [
            {"option": "Enable MSS clamping on ingress router temporarily", "pros": "No CNI reload needed", "cons": "Does not fix underlying policy drift"},
        ],
    },
    "infrastructure_degradation": {
        "recommended_action": "Bound in-memory cache capacity (max_entries + TTL eviction) or roll back offending memory-leaking release.",
        "technical_explanation": "Unbounded heap cache allocation saturates container cgroup limits, inducing GC thrashing and OOMRisk.",
        "expected_impact": ["Heap utilization stabilizes below 70%", "GC pause spikes cease"],
        "business_impact": "Prevents cascading pod OOMKills and tail-latency outages.",
        "preconditions": ["Check Redis cache headroom before bounding local pod cache."],
        "potential_risks": ["Higher cache miss ratio toward Redis downstream if max_entries is too low."],
        "risk_severity": "HIGH",
        "validation_plan": ["Verify heap utilization < 75% and zero GC pause spikes over 30 minutes."],
        "success_criteria": ["jvm_heap_utilization_pct < 75%", "0 OOMKill events"],
        "rollback_plan": ["Roll back container image tag via CD pipeline."],
        "rollback_triggers": ["Downstream Redis latency exceeds 50ms p95", "Heap continues climbing > 85%"],
        "alternative_options": [
            {"option": "Temporarily increase container memory limit as bridge mitigation", "pros": "Buys time during hotfix", "cons": "Does not fix unbounded leak"},
        ],
    },
    "data_quality_anomaly": {
        "recommended_action": "Correct upstream CDC transform field mapping so required attributes are preserved and quarantine affected batch.",
        "technical_explanation": "Misconfigured CDC masking transform stripped attributes, causing downstream feature-store null ratio breach.",
        "expected_impact": ["Null ratio drops below 5% SLA", "Feature store integrity restored"],
        "business_impact": "Protects fraud/scoring ML models from silent feature degradation.",
        "preconditions": ["Confirm CDC offset watermark and schema mapping config."],
        "potential_risks": ["ML predictions produced during outage window may need re-scoring."],
        "risk_severity": "MEDIUM",
        "validation_plan": ["Run read-only data quality assertion confirming null_ratio < 2%."],
        "success_criteria": ["null_ratio < 2% over 3 consecutive batches", "0 DQ_NULL_THRESHOLD_BREACH alerts"],
        "rollback_plan": ["Revert CDC connector transform configuration to prior revision."],
        "rollback_triggers": ["PII leaks detected in unmasked fields or null_ratio persists > 5%"],
        "alternative_options": [
            {"option": "Enable dead-letter quarantine for null-corrupted events", "pros": "Protects downstream ML model immediately", "cons": "Temporary completeness drop"},
        ],
    },
    "application_dependency_failure": {
        "recommended_action": "Right-size per-pod DB connection pool limits, introduce PgBouncer pooling, or tune HPA ceiling within DB max_connections.",
        "technical_explanation": "Aggregate pod pool connections exceeded database replica max_connections limit, causing connection starvation.",
        "expected_impact": ["Connection pool wait drops < 25ms", "FATAL too many clients errors stop"],
        "business_impact": "Restores catalog search and transactional API availability.",
        "preconditions": ["Verify current replica max_connections and CPU headroom via read-only query."],
        "potential_risks": ["Lowering per-pod pool size may queue burst traffic if HPA scales aggressively."],
        "risk_severity": "HIGH",
        "validation_plan": ["Confirm db_pool_wait_ms p95 < 30ms for 15 minutes."],
        "success_criteria": ["db_pool_wait_ms p95 < 30ms", "0 DB_CONN_POOL_EXHAUSTED errors"],
        "rollback_plan": ["Restore previous replica HPA ceiling and pool sizing configuration."],
        "rollback_triggers": ["Application thread queue timeouts increase"],
        "alternative_options": [
            {"option": "Enable transaction-mode PgBouncer sidecar/proxy", "pros": "Multiplexes connections efficiently", "cons": "Requires prepared-statement review"},
        ],
    },
    "gcp_service_degradation": {
        "recommended_action": "Isolate ad-hoc backfill job to a separate slot reservation so streaming ingestion retains guaranteed slots.",
        "technical_explanation": "Concurrent batch backfill consumed 90% of shared GCP BigQuery slot reservation, throttling streaming writes.",
        "expected_impact": ["Streaming insert latency returns < 150ms", "Backfill proceeds cleanly in isolated pool"],
        "business_impact": "Protects real-time clickstream SLA while allowing batch backfill safely.",
        "preconditions": ["Inspect GCP slot reservation quota capacity in read-only Billing/Admin console."],
        "potential_risks": ["Ad-hoc backfill completion extends proportionally to reduced slot pool."],
        "risk_severity": "MEDIUM",
        "validation_plan": ["Verify bq_insert_latency_ms p95 < 200ms over 15 minutes."],
        "success_criteria": ["bq_insert_latency_ms p95 < 200ms", "0 GCP_BQ_SLOT_CONTENTION errors"],
        "rollback_plan": ["Restore prior slot assignment policy in GCP reservation console."],
        "rollback_triggers": ["Backfill job breaches batch SLA deadline"],
        "alternative_options": [
            {"option": "Schedule backfill exclusively during off-peak UTC window", "pros": "Zero extra reservation spend", "cons": "Delays ad-hoc run"},
        ],
    },
    "multi_domain_cascade": {
        "recommended_action": "Stabilize downstream dependency capacity first (DB connection pooling/quota), then restore upstream worker concurrency and flush buffer settings via reviewed PR.",
        "technical_explanation": "Simultaneous resource saturation downstream and worker backpressure upstream compounded queue exhaustion across multiple failure domains.",
        "expected_impact": ["Downstream connection starvation clears", "Upstream ingestion lag drains to baseline"],
        "business_impact": "Eliminates compounding multi-tier outage across streaming and storage layers.",
        "preconditions": ["Verify downstream DB max_connections headroom before restoring full upstream worker concurrency."],
        "potential_risks": ["Restoring upstream throughput before fixing downstream pool exhaustion will re-trigger connection timeouts."],
        "risk_severity": "CRITICAL",
        "validation_plan": ["Verify DB pool wait < 30ms first, then confirm consumer lag declines over 15 minutes."],
        "success_criteria": ["db_pool_wait_ms < 30ms", "consumer_lag_records < 200"],
        "rollback_plan": ["Revert both pipeline and replica scaling configuration commits in sequence via GitOps."],
        "rollback_triggers": ["Cascading error rate or DB connection saturation rebounds"],
        "alternative_options": [
            {"option": "Throttle ingestion rate temporarily while introducing PgBouncer", "pros": "Protects database immediately", "cons": "Temporary ingestion lag"},
        ],
    },
}


def generate_remediation_advisory(
    failure_domain: str,
    diagnosis: Dict[str, Any],
    severity: str,
    affected_services: List[str],
    confidence: Dict[str, Any],
    evidence_records: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    """Generate complete 12-field advisory-only remediation package (NEVER executes)."""
    ev_list = evidence_records or []
    missing_info = list(diagnosis.get("missing_information") or [])

    if diagnosis.get("status") == "INCONCLUSIVE":
        return {
            "recommended_action": "HOLD: Gather missing logs, distributed traces, schema diffs, and dependency telemetry before taking operational action.",
            "recommendation": "HOLD: Gather missing logs, distributed traces, schema diffs, and dependency telemetry before taking operational action.",
            "technical_explanation": "Root cause validation returned INCONCLUSIVE due to insufficient or conflicting evidence; blind operational mutations risk compounding the outage.",
            "expected_impact": ["Prevents unsafe unverified production changes", "Establishes verified causal basis on re-investigation"],
            "expected_outcome": "Sufficient evidence to confirm or refute root cause without guesswork.",
            "affected_components": affected_services,
            "preconditions": ["Verify observability agent health and log/trace shipping pipelines."],
            "potential_risks": ["Acting without verified root cause risks masking symptoms or inducing secondary outages."],
            "technical_risks": ["Acting without verified root cause risks masking symptoms or inducing secondary outages."],
            "risk_severity": "HIGH",
            "business_impact": "Protects production stability until definitive evidence is captured.",
            "validation_plan": ["Re-run SEYONEX autonomous investigation once missing telemetry sources are restored."],
            "validation_procedure": ["Re-run SEYONEX autonomous investigation once missing telemetry sources are restored."],
            "success_criteria": ["Evidence Validator attains >= 2 supporting modalities with zero unresolved conflicts"],
            "rollback_plan": ["No operational change recommended; no rollback needed."],
            "rollback_procedure": ["No operational change recommended; no rollback needed."],
            "rollback_triggers": ["N/A — investigation hold state"],
            "missing_information": missing_info or ["Additional corroborating logs/traces required"],
            "remediation_options": [],
            "execution_permitted": False,
            "execution_mode": "ADVISORY_ONLY_NO_EXECUTION",
        }

    if diagnosis.get("status") == "FALSE_ALARM":
        return {
            "recommended_action": "NO ACTION REQUIRED: Close alert as benign operational variance after standard passive observation.",
            "recommendation": "NO ACTION REQUIRED: Close alert as benign operational variance after standard passive observation.",
            "technical_explanation": "Hybrid Z-score and IsolationForest analysis confirmed telemetry remained within historical operational baseline with zero corroborating errors.",
            "expected_impact": ["Zero unnecessary engineer intervention or service disruption"],
            "expected_outcome": "Zero unnecessary engineer intervention or disruption.",
            "affected_components": affected_services,
            "preconditions": ["Confirm error budget and SLO burn rate remain nominal."],
            "potential_risks": ["Minimal; continue passive threshold monitoring."],
            "technical_risks": ["Minimal; continue passive threshold monitoring."],
            "risk_severity": "LOW",
            "business_impact": "Reduces alert fatigue and preserves engineering focus.",
            "validation_plan": ["Observe metric over next 15-minute window."],
            "validation_procedure": ["Observe metric over next 15-minute window."],
            "success_criteria": ["Metric remains < 3.0 sigma from baseline"],
            "rollback_plan": ["None required."],
            "rollback_procedure": ["None required."],
            "rollback_triggers": ["Metric exceeds 3.0 sigma with corroborating ERROR logs"],
            "missing_information": missing_info,
            "remediation_options": [],
            "execution_permitted": False,
            "execution_mode": "ADVISORY_ONLY_NO_EXECUTION",
        }

    template = dict(_DOMAIN_TEMPLATES.get(
        failure_domain,
        {
            "recommended_action": f"Perform targeted read-only inspection of recent changes and dependency health on {', '.join(affected_services)}, then apply scoped fix via reviewed PR.",
            "technical_explanation": f"Observed {failure_domain} across {', '.join(affected_services)} requires verified config/code change under standard change control.",
            "expected_impact": ["Service SLIs return to historical baseline", "Error trace spans cease"],
            "business_impact": f"Mitigates {severity}-severity degradation across {', '.join(affected_services)}.",
            "preconditions": ["Peer SRE review of cited evidence records.", "Verify backup/snapshot state."],
            "potential_risks": ["Unfamiliar failure class requires staged canary verification."],
            "risk_severity": "HIGH" if severity in {"CRITICAL", "HIGH"} else "MEDIUM",
            "validation_plan": ["Monitor primary SLI metrics and error logs for 20 minutes post-change."],
            "success_criteria": ["Primary SLI within historical baseline for 20 minutes", "0 error logs"],
            "rollback_plan": ["Revert approved change via standard GitOps/CD rollback workflow."],
            "rollback_triggers": ["Error rate or latency rises above pre-change levels"],
            "alternative_options": [],
        },
    ))

    # Contextually enrich schema_mismatch recommendations using exact retrieved schema diff evidence
    schema_ev = next((e for e in ev_list if e.get("source_type") == "schema"), None)
    if failure_domain == "schema_mismatch" and schema_ev:
        p = (schema_ev.get("raw_observation") or {}).get("payload") or {}
        old_f = p.get("removed_field")
        new_f = p.get("added_field")
        target_ref = p.get("downstream_reference")
        if old_f and new_f:
            template["recommended_action"] = (
                f"Review semantic mapping between '{old_f}' and '{new_f}' and update downstream transformation "
                f"({target_ref or ', '.join(affected_services)}) via reviewed Git PR (or add compatibility alias)."
            )
            template["technical_explanation"] = (
                f"Verified schema metadata ({schema_ev['evidence_id']}) shows upstream renamed '{old_f}' -> '{new_f}', "
                f"leaving downstream transformation references stale."
            )

    options = [
        {"rank": 1, "action": template["recommended_action"], "selected": True, "risk_severity": template["risk_severity"]}
    ] + [
        {"rank": idx + 2, "action": opt["option"], "selected": False, "pros": opt["pros"], "cons": opt["cons"]}
        for idx, opt in enumerate(template.get("alternative_options", []))
    ]

    return {
        "recommended_action": template["recommended_action"],
        "recommendation": template["recommended_action"],
        "technical_explanation": template["technical_explanation"],
        "expected_impact": template["expected_impact"],
        "expected_outcome": "; ".join(template["expected_impact"]),
        "affected_components": affected_services,
        "preconditions": template["preconditions"],
        "prerequisites": template["preconditions"],
        "potential_risks": template["potential_risks"],
        "technical_risks": template["potential_risks"],
        "risk_severity": template["risk_severity"],
        "business_impact": template["business_impact"],
        "validation_plan": template["validation_plan"],
        "validation_procedure": template["validation_plan"],
        "success_criteria": template["success_criteria"],
        "rollback_plan": template["rollback_plan"],
        "rollback_procedure": template["rollback_plan"],
        "rollback_triggers": template["rollback_triggers"],
        "missing_information": missing_info,
        "remediation_options": options,
        "severity": severity,
        "confidence_classification": confidence.get("classification", "MODERATE"),
        "execution_permitted": False,
        "execution_mode": "ADVISORY_ONLY_NO_EXECUTION",
    }
