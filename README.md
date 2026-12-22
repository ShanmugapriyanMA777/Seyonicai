# SEYONEX AI — Autonomous Incident Intelligence & Remediation Advisory Platform

> **IITM FedEx SMART Center Hackathon: Self-Healing Platform**  
> **Strict Advisory Guarantee:** SEYONEX AI is a read-only autonomous investigation and remediation advisory system. It **never** modifies, restarts, deploys, deletes, updates, or executes operational actions against production systems.

## Key Capabilities

### Level 01 — Incident Detection & Root Cause Diagnosis
- **Hybrid ML Anomaly Detection:** Combines Z-score, rolling averages, and Scikit-learn `IsolationForest` to separate genuine incidents from benign operational noise.
- **Universal Multi-Agent LangGraph Orchestration:** 8 specialized Level 01 agents (`SignalObserver` → `IncidentDetector` → `HypothesisGenerator` → `EvidenceInvestigator` → `TimelineReconstructor` → `DependencyAnalyst` → `RootCauseIntelligence` → `EvidenceValidator`) operating over a typed `InvestigationState`.
- **Evidence Provenance & Integrity:** Every root-cause claim cites verified `EV-xxx` evidence IDs tied to retrieved tool reference IDs; returns `INCONCLUSIVE` when evidence is insufficient.
- **Empirically Calibrated Confidence Intelligence:** Multi-factor scoring across evidence quality, source reliability, temporal alignment, metric strength, trace correlation, dependency fit, and contradiction penalties.

### Level 02 — Remediation Advisory & Human Approval
- **Remediation Advisor (Agent 09):** Generates corrective recommendations, expected outcomes, technical risks, business impact, prerequisites, validation procedures, and rollback plans without execution capability.
- **Approval Package Generator (Agent 10):** Produces `approval_package.json` and `approval_report.md` and records human decisions (`APPROVE`, `REJECT`, `REQUEST_MORE_INVESTIGATION`) enforced by database constraint `ck_approval_never_executes (executed_remediation = 0)`.

### Innovative Intelligence Features
- **Incident Time Machine:** Chronological event reconstruction distinguishing correlation from causation.
- **Evidence DNA Graph (React Flow):** Interactive provenance graph connecting incidents, anomalies, evidence records, hypotheses, and service origins.
- **Hypothesis Tournament:** Side-by-side competition of competing causes scored strictly on supporting, contradictory, and missing evidence.
- **Failure Propagation Map (React Flow):** Upstream/downstream topology distinguishing `CONFIRMED` vs `INFERRED` relationships.

---

## Quick Start (Local Development)

### 1. Backend (Python 3.11+ / FastAPI / LangGraph)
```powershell
cd C:\Users\kirut\.gemini\antigravity\scratch\SEYONEX-AI
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend (React 18 / Vite / JavaScript & JSX Only)
```powershell
cd C:\Users\kirut\.gemini\antigravity\scratch\SEYONEX-AI\frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. One-Command Docker Compose
```bash
docker compose up --build
```
Services started:
- PostgreSQL + `pgvector` (`5432`)
- SEYONEX FastAPI Backend (`8000`)
- SEYONEX React Enterprise UI via Nginx (`5173`)
- Prometheus (`9090`)

---

## Testing & Automated Evaluation
```powershell
# Run full unit, security, provenance, unseen-incident, and API integration tests
.\.venv\Scripts\python.exe -m pytest -v tests/test_seyonex.py

# Run 13-scenario automated evaluation (9 standard + 4 unseen scenarios)
.\.venv\Scripts\python.exe -m evaluation.runner
```

## Repository Structure
- `backend/` — FastAPI routes, WebSockets, 19-table SQLAlchemy ORM, LangGraph orchestrator, 10 agents, read-only tool registry, security guardrails, and advisory/approval generators
- `frontend/` — 15-page JavaScript/JSX Enterprise Command Center (Deep Navy + Electric Cyan)
- `telemetry_simulator/` — Reusable synthetic telemetry generator (`[SIMULATED]` labeled, ground truth isolated)
- `evaluation/` — Automated benchmark runner and generated approval/evaluation artifacts
- `tests/` — Pytest suite covering security, ML detection, provenance, unseen incidents, and end-to-end APIs
- `architecture/` — System architecture, multi-agent workflow, ER schema, security documentation, design doc, presentation, and live demo script
