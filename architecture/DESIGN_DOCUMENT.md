# SEYONEX AI — Technical Design Document (4-Page Executive Specification)

## Page 1: Vision, Problem Statement & Advisory Boundary
Modern cloud and data platforms span ingestion streams, transformation pipelines, relational warehouses, microservices, identity providers, and managed cloud services. When an abnormal metric fires, engineers lose critical MTTR jumping manually across dashboards, logs, traces, and deployment commits.

**SEYONEX AI** automates this entire investigation pipeline while preserving strict operational safety:
> `ONE ABNORMAL SIGNAL → AUTONOMOUS INVESTIGATION → EVIDENCE CORRELATION → ROOT CAUSE DIAGNOSIS → REMEDIATION ADVISORY → HUMAN APPROVAL PACKAGE`

Crucially, **SEYONEX AI is strictly an advisory system, never an autonomous operating system**. Every connector, SQL query, tool specification, API endpoint, and database constraint guarantees zero mutations against investigated systems.

## Page 2: Universal Multi-Agent Architecture (LangGraph)
SEYONEX replaces brittle incident playbooks with a **Universal Investigation Engine** (`backend/orchestration/graph.py`) that never hardcodes scenario IDs, service names, or canned conclusions:
1. **Agent 01 — Signal Observer:** Normalizes raw alerts and quarantines untrusted text against prompt injection.
2. **Agent 02 — Incident Detector:** Queries historical metric baselines and applies Z-score + rolling average + Scikit-learn `IsolationForest` to filter false alarms from genuine incidents, then dynamically classifies the failure domain.
3. **Agent 03 — Hypothesis Generator:** Produces competing hypotheses (change regression, dependency propagation, resource/quota/credential exhaustion, and null hypothesis).
4. **Agent 04 — Evidence Investigator:** Executes 6 allowlisted read-only tools (`query_logs_readonly`, `query_metrics_readonly`, `query_traces_readonly`, `inspect_config_readonly`, `inspect_deployments_readonly`, `search_historical_incidents_readonly`) and binds every observation to a verified `EV-xxx` record and `reference_id`.
5. **Agent 05 — Timeline Reconstructor (Time Machine):** Orders events chronologically while explicitly flagging correlation vs. causation.
6. **Agent 06 — Dependency Analyst (Propagation Map):** Maps upstream/downstream paths and separates `CONFIRMED` topology from `INFERRED` trace edges.
7. **Agent 07 — Root Cause Intelligence (Hypothesis Tournament & Confidence):** Scores hypotheses strictly against supporting, contradictory, and missing evidence, and computes an empirically calibrated confidence score (`confidence-calibrated-v1.0`).
8. **Agent 08 — Evidence Validator:** Verifies every cited `EV-xxx` exists in retrieved records, rejects unsupported claims, triggers bounded retries when needed, and enforces `INCONCLUSIVE` when evidence is insufficient.
9. **Agent 09 — Remediation Advisor (Level 02):** Synthesizes corrective actions, technical risks, prerequisites, validation checks, and rollback procedures.
10. **Agent 10 — Approval Package Generator (Level 02):** Produces `approval_package.json` and `approval_report.md` and records `APPROVE`, `REJECT`, or `REQUEST_MORE_INVESTIGATION` with `executed_remediation = False`.

## Page 3: Security Architecture, Provenance & Data Model
- **19-Table Normalized Schema (`backend/database/models.py`):** Captures RBAC (`roles`, `users`), telemetry & connectors (`data_sources`, `monitored_services`, `telemetry_events`, `anomalies`), investigation state (`incidents`, `investigations`, `agent_executions`), provenance (`evidence_records`, `root_cause_hypotheses`, `diagnosis_reports`, `confidence_assessments`, `dependency_relationships`), governance (`approval_packages`, `approval_decisions`, `audit_logs`), and benchmarking (`model_registry`, `evaluation_runs`).
- **Prompt-Injection Defense:** Retrieved logs, configs, and trace payloads are sanitized (`backend/security/sanitizer.py`) and wrapped as `<UNTRUSTED_OBSERVATION>` so adversarial telemetry can never alter instructions or escalate tool permissions.
- **Secret & PII Redaction:** Bearer tokens, API keys, private keys, emails, and SSNs are masked before persistence or reasoning.

## Page 4: Empirical Evaluation & Enterprise Command Center
Evaluated on **13 isolated scenarios** (`SEYONEX-Standard-9 + Unseen-4`, with ground truth strictly hidden from agents) via `python -m evaluation.runner` (`EVAL-F816727506`):
- **Detection Precision / Recall:** `1.00` / `1.00` (`0.00` False-Positive Rate)
- **Root-Cause Accuracy:** `1.00` across all 13 scenarios (including unseen mTLS cert expiry, unseen GCP BigQuery slot contention, benign false alarm, and insufficient-evidence `INCONCLUSIVE`)
- **Citation Correctness / Unsupported Claims:** `1.00` / `0.00`
- **Confidence Calibration Error:** `0.0557` | **Average Latency:** `535.74 ms` | **Security Violations:** `0`

The React 18 JavaScript/JSX Command Center delivers 15 interactive operational views (Executive Dashboard, Live Monitoring, Incident Detection Center, Investigation Workspace, Root Cause Analysis, Incident Time Machine, Evidence DNA Graph, Hypothesis Tournament, Failure Propagation Map, Agent Activity Center, Remediation Advisory, Approval Management, Investigation Reports, Security & Audit Center, and Data Source Integration).
