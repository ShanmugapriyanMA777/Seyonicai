# SEYONEX AI — 19-Table Normalized Database Schema

```mermaid
erDiagram
    roles ||--o{ users : assigns
    data_sources ||--o{ monitored_services : provides
    data_sources ||--o{ telemetry_events : ingests
    incidents ||--o{ investigations : tracks
    investigations ||--o{ agent_executions : logs
    incidents ||--o{ evidence_records : collects
    investigations ||--o{ evidence_records : retrieves
    incidents ||--o{ root_cause_hypotheses : evaluates
    investigations ||--o{ root_cause_hypotheses : scores
    incidents ||--o{ diagnosis_reports : produces
    investigations ||--o{ diagnosis_reports : generates
    incidents ||--o{ confidence_assessments : calibrates
    investigations ||--o{ confidence_assessments : computes
    incidents ||--o{ approval_packages : packages
    investigations ||--o{ approval_packages : builds
    approval_packages ||--o{ approval_decisions : records
    incidents ||--o{ approval_decisions : authorizes
```

### Complete 19-Table Inventory (`backend/database/models.py`)
1. `roles` — RBAC roles with `read_only_enforced`
2. `users` — Engineers and auditors linked to roles
3. `data_sources` — Read-only connectors (`CheckConstraint("is_read_only = 1")`)
4. `monitored_services` — Service catalog, domain, tier, health status
5. `telemetry_events` — Indexed metrics, logs, traces, config changes, deployments + retention expiry
6. `anomalies` — Z-score & IsolationForest anomaly detections
7. `incidents` — Detected incidents with severity, domain, and `[SIMULATED]` flag
8. `investigations` — Versioned LangGraph runs, checkpoints, latency, token & tool counts
9. `agent_executions` — Per-agent step telemetry and durations
10. `evidence_records` — Provenance-verified observations (`EV-xxx`, `reference_id`, `integrity_status`)
11. `root_cause_hypotheses` — Competing Hypothesis Tournament records
12. `diagnosis_reports` — Level 01 explainable root-cause diagnosis & cited evidence
13. `confidence_assessments` — Multi-factor calibrated confidence breakdowns
14. `dependency_relationships` — Upstream/downstream edges (`CONFIRMED` vs `INFERRED`)
15. `approval_packages` — Versioned Level 02 JSON + Markdown packages
16. `approval_decisions` — Human decisions (`CheckConstraint("executed_remediation = 0")`)
17. `audit_logs` — Immutable read-only operations & policy audit trail
18. `model_registry` — Registered reasoning model & prompt versions
19. `evaluation_runs` — Automated benchmark results across standard + unseen datasets
