# SEYONEX AI — Model, Prompt, Token, Tool-Call & External Service Declarations

## 1. Model and Prompt Version Declaration
- **Model Identifier:** `seyonex-analytical-orchestrator`
- **Model Version:** `1.0.0-evidence-grounded`
- **Prompt Version:** `seyonex-prompts-v1.0.0`
- **Execution Mode:** Evidence-grounded deterministic analytical orchestrator (with optional `OPENAI_API_KEY` / `GOOGLE_API_KEY` configuration support constrained to retrieved `EV-xxx` citations).
- **Calibrated Confidence Formula:** `confidence-calibrated-v1.0` (empirically weighted scoring across evidence quality, source reliability, temporal consistency, metric strength, trace correlation, dependency fit, historical alignment, and contradiction penalties — never LLM self-report).

## 2. Token and Tool-Call Usage Declaration (Observed Benchmark `EVAL-F816727506`)
- **Dataset:** `SEYONEX-Standard-9 + Unseen-4` (13 scenarios total: 9 standard + 4 unseen including false-alarm and insufficient-evidence cases)
- **Total Tokens Across 13 Investigations:** `18,005` tokens (~`1,385` tokens per full 10-agent investigation)
- **Total Read-Only Tool Calls Across 13 Investigations:** `104` calls (`8` read-only tool calls per investigation: 1 metrics check in Agent 02, 6 evidence queries in Agent 04, 1 dependency topology query in Agent 06)
- **Average End-to-End Investigation Latency:** `535.74 ms`
- **Security Violations:** `0`

## 3. External Service Declaration
- **Local / Default Mode:** Runs self-contained with local SQLite (`seyonex.db`) and the clearly labeled `[SIMULATED]` Synthetic Telemetry Simulator (`telemetry_simulator/generator.py`).
- **Production / Docker Mode:** Configured via `docker-compose.yml` for PostgreSQL + `pgvector` (`pgvector/pgvector:pg16`), Prometheus (`prom/prometheus:v2.54.1`), and optional read-only HTTP/IAM connectors (`PROMETHEUS_READONLY_URL`, `OPENSEARCH_READONLY_URL`, `OTEL_COLLECTOR_READONLY_URL`, `GCP_PROJECT_ID`).
- **Zero External Write Integrations:** No deployment, infrastructure mutation, or production execution APIs are connected or permitted.
