# SEYONEX AI — Four-Page Technical Design Document

**Project:** SEYONEX AI — Autonomous Incident Intelligence & Remediation Advisory System  
**Tagline:** *"From Signal to Root Cause. From Diagnosis to Approved Action."*  
**Team:** SEYONIC (`KIRUTHIKA S`, `SHANMUGAPRIYAN M A`)  
**Development Environment:** Google Antigravity  

---

## Page 1: Vision, Problem Statement & Strict Advisory Boundary

Modern cloud data platforms span streaming ingestion pipelines, schema registries, dbt/SQL warehouses, microservice APIs, identity providers, and analytical dashboards. When an abnormal metric fires, on-call engineers spend critical time manually correlating telemetry across logs, metrics, traces, schema diffs, and deployment history. Meanwhile, naive automated remediation carries severe production risk.

**SEYONEX AI** solves this bottleneck through a strictly read-only **Autonomous Incident Intelligence & Remediation Advisory System**:

> `ONE ABNORMAL SIGNAL -> AUTONOMOUS INVESTIGATION -> EVIDENCE CORRELATION -> VALIDATED ROOT CAUSE -> REMEDIATION ADVISORY -> HUMAN APPROVAL PACKAGE`

**Core Architectural Principle:** *Autonomous Investigation. Zero Operational Control.*  
SEYONEX AI must diagnose failures, trace dependencies, quantify confidence, and prepare complete Level 2 engineering approval packages — and it must **NEVER** execute remediation, alter schemas, run DDL/DML SQL, restart services, or deploy code.

---

## Page 2: Ten-Agent LangGraph Orchestration & Intelligence Engine

SEYONEX AI orchestrates **ten standalone agent modules** (`backend/agents/`) over a shared typed `InvestigationState` compiled into a LangGraph `StateGraph` (`backend/orchestration/graph.py`):

1. **Agent 01 (`signal_observer.py`) — Signal Observer:** Parses structured/unstructured signals, normalizes metadata, and quarantines untrusted text into `<UNTRUSTED_OBSERVATION>` blocks after secret/PII masking and prompt-injection neutralization.
2. **Agent 02 (`incident_detector.py`) — Incident Detector:** Queries historical metric baselines via read-only tools and combines Z-score, rolling averages, and Scikit-learn `IsolationForest` to separate genuine incidents from benign operational variance, assigning severity and classifying failure domains via weighted multi-keyword scoring.
3. **Agent 03 (`hypothesis_generator.py`) — Hypothesis Generator:** Produces competing root-cause hypotheses with explicit supporting and contradicting evidence requirements to avoid premature conclusions.
4. **Agent 04 (`evidence_investigator.py`) — Evidence Investigator:** Invokes 7 read-only allowlisted tools (logs, metrics, traces, schema metadata, configs, deployments, and incident history) plus **FAISS hybrid semantic + keyword retrieval** (`backend/intelligence/vector_retrieval.py`), stamping every observation with SHA-256 `content_hash`, `collection_method`, and `trust_classification`.
5. **Agent 05 (`timeline_reconstructor.py`) — Timeline Reconstructor (Incident Time Machine):** Orders schema/config changes, error logs, metric spikes, traces, and initial signal chronologically while distinguishing correlation from causation.
6. **Agent 06 (`dependency_analyst.py`) — Dependency Analyst (Failure Propagation Map):** Constructs a directed `NetworkX` (`nx.DiGraph`) multi-tier topology (`source_db -> api -> etl_job -> warehouse -> dashboard`), separating `SUSPECTED_ORIGIN`, `CONFIRMED_FAILURE` (evidence-backed only), `DOWNSTREAM_AFFECTED`, `HEALTHY`, and `UNKNOWN`.
7. **Agent 07 (`root_cause_intelligence.py`) — Root Cause Intelligence:** Evaluates all hypotheses in the **Hypothesis Tournament**, reconstructs step-by-step causal chains, detects conflicting evidence, and computes empirically calibrated confidence (`backend/diagnosis/confidence.py`).
8. **Agent 08 (`evidence_validator.py`) — Evidence Validator (Evidence DNA Graph):** Verifies every cited `EV-xxx` exists with matching content hashes, assigns `SUPPORTED` / `CONTRADICTED` / `INSUFFICIENT_EVIDENCE` / `INCONCLUSIVE` hypothesis statuses, triggers bounded evidence retries, enforces `INCONCLUSIVE – ADDITIONAL EVIDENCE REQUIRED` when evidence is weak or conflicting, and builds the Evidence DNA Graph.
9. **Agent 09 (`remediation_advisor.py`) — Remediation Advisor (Level 2):** Produces all 12 advisory fields (recommended action, technical explanation, expected impact, affected components, preconditions, potential risks, risk severity, validation plan, success criteria, rollback plan, rollback triggers, missing information) with `execution_permitted = false`.
10. **Agent 10 (`approval_package_generator.py`) — Approval Package Generator (Level 2):** Compiles Section-13 JSON (`PENDING_HUMAN_APPROVAL`, `execution_permitted = false`), Markdown reports, and ReportLab PDF exports (`backend/governance/exporter.py`).

---

## Page 3: Read-Only Security Architecture & PostgreSQL Schema

### Defense-in-Depth Read-Only Security (`backend/security/`)
- **Zero Write Tools:** `ALLOWED_TOOL_NAMES` (`guardrails.py`) permits only 9 `*_readonly` tools (`access_level = "READ_ONLY"`). Prohibited operational verbs raise `ReadOnlyPolicyError`.
- **SELECT-Only SQL & GET/HEAD-Only HTTP:** `validate_sql_select_only` blocks stacked queries (`;`) and any non-`SELECT`/`WITH` statements; `validate_http_method` blocks `POST`/`PUT`/`DELETE`/`PATCH`.
- **Prompt-Injection Defense & Redaction:** Retrieved logs, configs, and schema payloads are sanitized (`sanitizer.py`), secret/PII patterns (Bearer tokens, API keys, emails, SSNs, cards) are masked, and injection payloads are neutralized as `[NEUTRALIZED_INJECTION:<type>]` and wrapped as data only.
- **RBAC & Immutable CheckConstraints:** Reviewer approvals require `SRE_APPROVER` role (`rbac.py`), and database constraints enforce `is_read_only = true` (`data_sources`), `access_level = 'READ_ONLY'` (`tool_calls`), `execution_permitted = false` (`recommendations`, `approval_packages`), and `executed_remediation = false` (`approval_decisions`).

### Normalized PostgreSQL + Alembic Schema (`backend/database/models.py`)
Managed via Alembic (`alembic/`) with UUID primary keys, foreign keys, timestamps, indexes, and `JSONB` metadata across 28 tables covering `users`, `roles`, `signals`, `incidents`, `investigations`, `agent_runs`, `tool_calls`, `evidence`, `hypotheses`, `incident_timeline`, `dependencies`, `diagnoses`, `confidence_assessments`, `recommendations`, `risk_assessments`, `impact_assessments`, `validation_plans`, `rollback_plans`, `approval_packages`, `approval_decisions`, `audit_logs`, `scenario_fixtures`, `telemetry_events`, `anomalies`, `data_sources`, `monitored_services`, `model_registry`, and `evaluation_runs`.

---

## Page 4: Empirical Evaluation, Observability & Enterprise UI

### Automated Evaluation Benchmark (`EVAL-33218F5AF9`)
Executed via `python -m evaluation.runner` across **19 isolated scenarios** (`15` standard scenarios including the Primary `customer_segment -> customer_tier` Schema Change Demo, duplicate records, missing upstream data, simultaneous cascade, conflicting evidence, false alarm, and prompt injection in logs, plus `4` unseen evaluation scenarios):
- **Detection Precision / Recall / FPR:** `1.0000` / `1.0000` / `0.0000`
- **Failure Domain Classification Accuracy:** `1.0000` (19 / 19)
- **Root-Cause Diagnosis Accuracy:** `1.0000` (19 / 19)
- **Citation Correctness / Unsupported Claim Rate:** `1.0000` / `0.0000`
- **Timeline Ordering Accuracy / Recommendation Quality / Approval Safety:** `1.0000` / `1.0000` / `1.0000`
- **Confidence Calibration Error:** `0.0551`
- **Average End-to-End Investigation Latency:** `210.78 ms`
- **Security Violations:** `0`

### Observability & 12-Page React Enterprise Console
- Backend exports live Prometheus metrics at `/metrics` and OpenTelemetry traces per investigation/agent stage.
- React 18 + Vite + Tailwind CSS + React Flow + Recharts frontend (`Deep Navy`, `Dark Charcoal`, `White`, `Controlled Orange`) provides Command Center, Incident Intake (manual + JSON upload + scenarios), Investigation Workspace, Incident Time Machine, Evidence DNA Graph, Hypothesis Tournament, Failure Propagation Map, Root Cause Analysis, Remediation Advisor, Human Approval Center (JSON/MD/PDF exports), Audit Center (JSON/MD exports), and System Settings.
