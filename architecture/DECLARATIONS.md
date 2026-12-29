# SEYONEX AI — Model, Prompt, Token, Tool-Call & External Service Declarations

**Team:** SEYONIC (`KIRUTHIKA S`, `SHANMUGAPRIYAN M A`)

## 1. Model and Prompt Version Declaration
- **Model Identifier:** `seyonex-analytical-orchestrator`
- **Model Version:** `2.0.0-evidence-grounded`
- **Prompt Version:** `seyonex-prompts-v2.0.0`
- **Execution Mode:** Evidence-grounded deterministic analytical orchestrator (with optional `OPENAI_API_KEY` / `GOOGLE_API_KEY` support via `.env`).
- **Calibrated Confidence Formula:** `confidence-calibrated-v2.0` (multi-factor weighted scoring across evidence quality, source reliability, temporal consistency, metric strength, trace correlation, dependency fit, historical alignment, and contradiction penalties).

## 2. Token and Tool-Call Usage Declaration (Measured Benchmark `EVAL-33218F5AF9`)
- **Dataset:** `SEYONEX-Standard-15 + Unseen-4` (19 scenarios total: 15 standard including Primary Schema Change Demo + 4 unseen scenarios)
- **Total Accounting Tokens Across 19 Investigations:** `26,695` tokens (`1,405` per full 10-agent investigation)
- **Total Read-Only Tool Calls Across 19 Investigations:** `171` calls (`9` read-only tool calls per investigation: 1 metrics query in Agent 02, 7 evidence queries in Agent 04, 1 dependency topology query in Agent 06)
- **Average End-to-End Investigation Latency:** `210.78 ms`
- **Security Violations:** `0`

## 3. External Service Declaration
- **Default / Production Mode:** Configured via `docker-compose.yml` for PostgreSQL + `pgvector` (`pgvector/pgvector:pg16`), Alembic migrations, Prometheus `/metrics`, OpenTelemetry tracing, and optional GET-only observability connectors (`PROMETHEUS_READONLY_URL`, `OPENSEARCH_READONLY_URL`, `OTEL_COLLECTOR_READONLY_URL`, `GCP_PROJECT_ID`).
- **Simulated Fixtures:** All local synthetic telemetry streams are tagged `is_simulated=True` and `[SIMULATED]`.
- **Zero External Write Integrations:** No deployment, infrastructure mutation, or production execution APIs exist.
