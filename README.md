# SEYONEX AI — Autonomous Incident Intelligence & Remediation Advisory System

> **"From Signal to Root Cause. From Diagnosis to Approved Action."**  
> **Team SEYONIC:** `KIRUTHIKA S` & `SHANMUGAPRIYAN M A`  
> **Core Safety Principle:** *Autonomous Investigation. Zero Operational Control.* SEYONEX AI is strictly read-only and **never** executes remediations, SQL mutations, deployments, or infrastructure changes.

---

## Overview & Capabilities

### Level 1 — Autonomous Incident Intelligence
- **Signal Observation & Prompt-Injection Quarantine (`signal_observer.py`):** Normalizes inbound alerts, masks secrets/PII, neutralizes prompt injections, and wraps observations in `<UNTRUSTED_OBSERVATION>` boundaries.
- **ML Anomaly Detection & Classification (`incident_detector.py`):** Combines Z-score, rolling averages, and Scikit-learn `IsolationForest` to filter false alarms from genuine incidents and classify failure domains dynamically.
- **Competing Hypothesis Generation (`hypothesis_generator.py`):** Formulates candidate hypotheses with supporting and contradicting evidence criteria.
- **Read-Only Multi-Modal Retrieval + FAISS Hybrid Search (`evidence_investigator.py`):** Queries logs, metrics, traces, schema metadata, configs, deployments, and incident history via 9 allowlisted read-only tools, stamping every record with a SHA-256 `content_hash`, `collection_method`, and `trust_classification`.
- **Incident Time Machine (`timeline_reconstructor.py`):** Reconstructs chronological event sequences distinguishing correlation from causation.
- **Failure Propagation Map (`dependency_analyst.py`):** Uses `NetworkX` (`nx.DiGraph`) on the backend and `React Flow` on the frontend to map multi-tier dependencies (`SUSPECTED_ORIGIN`, `CONFIRMED_FAILURE`, `DOWNSTREAM_AFFECTED`, `HEALTHY`, `UNKNOWN`).
- **Root Cause Intelligence (`root_cause_intelligence.py`):** Scores competing hypotheses, constructs step-by-step causal chains, detects evidence conflicts, and calculates calibrated confidence (`confidence-calibrated-v2.0`).
- **Evidence Validator & Evidence DNA Graph (`evidence_validator.py`):** Verifies all cited `EV-xxx` IDs and content hashes, rejects fabricated claims, and outputs `INCONCLUSIVE – ADDITIONAL EVIDENCE REQUIRED` when evidence is weak or conflicting.

### Level 2 — Remediation Advisory & Human Approval
- **Remediation Advisor (`remediation_advisor.py`):** Generates all 12 advisory structures (recommended action, technical explanation, expected impact, affected components, preconditions, potential risks, risk severity, validation plan, success criteria, rollback plan, rollback triggers, missing information) with `execution_permitted = false`.
- **Approval Package Generator (`approval_package_generator.py`):** Assembles Section-13 JSON (`PENDING_HUMAN_APPROVAL`), Markdown, and ReportLab PDF approval packages; enforces RBAC (`SRE_APPROVER`) and DB constraints (`executed_remediation = false`) on reviewer decisions (`APPROVE`, `REJECT`, `REQUEST_MORE_INVESTIGATION`).

---

## Verified Local Setup Instructions

### 1. Start PostgreSQL + `pgvector`
```bash
docker compose up -d postgres
```
Or run locally via Docker:
```bash
docker run -d --name seyonex-postgres -e POSTGRES_USER=seyonex -e POSTGRES_PASSWORD=seyonex_readonly_pass -e POSTGRES_DB=seyonex -p 5432:5432 pgvector/pgvector:pg16
```

### 2. Backend Setup & Alembic Migrations
```bash
cp .env.example .env
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/alembic upgrade head
.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
API docs: `http://localhost:8000/docs` | Prometheus metrics: `http://localhost:8000/metrics`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Automated Tests & Measured Evaluation Results

```bash
# Run security, provenance, ML, FAISS retrieval, primary demo, unseen scenarios, and /api/v1 tests
.venv/bin/pytest -v tests/test_seyonex.py

# Run 19-scenario automated evaluation benchmark (15 standard + 4 unseen scenarios)
.venv/bin/python -m evaluation.runner
```

**Actual Measured Benchmark (`EVAL-33218F5AF9`):**
- **Tests (`tests/test_seyonex.py`):** `8 / 8 passed`
- **Scenarios Evaluated:** `19` (`15` standard including Primary `customer_segment -> customer_tier` Schema Change Demo + `4` unseen)
- **Precision / Recall / FPR:** `1.0` / `1.0` / `0.0`
- **Classification Accuracy / Root-Cause Accuracy:** `1.0` / `1.0`
- **Citation Correctness / Unsupported Claim Rate:** `1.0` / `0.0`
- **Timeline Accuracy / Recommendation Quality / Approval Safety:** `1.0` / `1.0` / `1.0`
- **Confidence Calibration Error:** `0.0551` | **Average Latency:** `210.78 ms` | **Security Violations:** `0`

---

## Repository Structure
- `backend/agents/` — 10 modular agent files (`signal_observer.py` … `approval_package_generator.py`)
- `backend/orchestration/` & `backend/orchestrator/` — LangGraph workflow & typed `InvestigationState`
- `backend/intelligence/` — Anomaly detection, calibrated confidence, FAISS hybrid vector retrieval, OpenTelemetry & Prometheus telemetry
- `backend/security/` & `backend/governance/` — Read-only guardrails, RBAC, prompt-injection sanitizer, audit logging, PDF exporter
- `backend/database/` & `alembic/` — 28 PostgreSQL UUID/JSONB models & Alembic migrations
- `scenarios/` & `telemetry_simulator/` — 15 standard + 4 unseen synthetic telemetry scenarios (`[SIMULATED]`)
- `frontend/` — 12+ page React/Vite/Tailwind/React Flow/Recharts console (Deep Navy, Dark Charcoal, White, Controlled Orange)
- `outputs/approval_packages/` & `outputs/reasoning_traces/` — Generated Primary Demo JSON/Markdown/PDF packages & agent traces
- `docs/`, `architecture/`, `usage_declaration/`, `evaluation/`, `tests/`
