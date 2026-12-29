# SEYONEX AI — Usage, Model, Token, Tool-Call & External Service Declaration

**Team:** SEYONIC (`KIRUTHIKA S`, `SHANMUGAPRIYAN M A`)  
**Platform:** SEYONEX AI v2.0.0 — Autonomous Incident Intelligence & Remediation Advisory System  

---

## 1. Model & Analytical Orchestration Declaration
- **Model Identifier:** `seyonex-analytical-orchestrator`
- **Model Version:** `2.0.0-evidence-grounded`
- **Prompt Version:** `seyonex-prompts-v2.0.0`
- **Default Execution Mode:** Local deterministic evidence-grounded orchestrator (runs with zero paid external API keys required; optional `OPENAI_API_KEY` / `GOOGLE_API_KEY` configurable via `.env`).
- **Confidence Calibration Formula:** `confidence-calibrated-v2.0` (multi-factor weighted scoring across evidence quality, source reliability, temporal alignment, metric strength, trace correlation, dependency fit, historical alignment, and contradiction penalties — never self-reported LLM confidence).
- **Hybrid Vector Retrieval:** `FAISS IndexFlatIP` cosine similarity over deterministic 128-dim L2-normalized semantic embeddings combined with lexical keyword scoring, metadata filtering, and source-aware weighting.

---

## 2. Measured Benchmark Usage (`EVAL-33218F5AF9`)
Executed deterministically via `.venv/bin/python -m evaluation.runner`:
- **Dataset:** `SEYONEX-Standard-15 + Unseen-4` (`19` total scenarios)
- **Total Accounting Tokens Across 19 Full Level-2 Investigations:** `26,695` tokens (`1,405` accounting units per 10-agent run)
- **Total Read-Only Tool Calls Across 19 Investigations:** `171` read-only tool calls (`9` read-only calls per investigation: 1 metrics baseline query in Agent 02 + 7 multi-modal evidence queries in Agent 04 + 1 dependency graph query in Agent 06)
- **Average End-to-End Investigation Latency:** `210.78 ms`
- **Detection Precision / Recall / FPR:** `1.0000` / `1.0000` / `0.0000`
- **Domain Classification Accuracy:** `1.0000`
- **Root-Cause Accuracy:** `1.0000`
- **Citation Correctness / Unsupported Claim Rate:** `1.0000` / `0.0000`
- **Timeline Accuracy / Recommendation Quality / Approval Safety:** `1.0000` / `1.0000` / `1.0000`
- **Confidence Calibration Error:** `0.0551`
- **Security Policy Violations:** `0`

---

## 3. External Services & Data Origin Declaration
- **Synthetic Evidence Clearly Labeled:** All local demonstration and evaluation telemetry events are clearly tagged `is_simulated=True`, `[SIMULATED]`, and `trust_classification="UNTRUSTED_SIMULATED_TELEMETRY"`.
- **Database:** PostgreSQL 16 + `pgvector` (`pgvector/pgvector:pg16`) managed with Alembic migrations (`alembic/`), with SQLite fallback supported for standalone unit tests.
- **Observability:** Local Prometheus `/metrics` endpoint and OpenTelemetry SDK in-memory span tracing (optional external `PROMETHEUS_READONLY_URL`, `OPENSEARCH_READONLY_URL`, `OTEL_COLLECTOR_READONLY_URL`, `GCP_PROJECT_ID` strictly constrained to HTTP `GET`/`HEAD`).
- **Zero Production Control:** No write-capable connectors, shell execution tools, Kubernetes/Terraform mutators, or deployment APIs exist anywhere in the codebase.
