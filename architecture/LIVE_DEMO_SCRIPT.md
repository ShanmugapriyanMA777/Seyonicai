# SEYONEX AI — Live Demonstration Script

> Canonical Live Demonstration Script is maintained in [docs/DEMO_SCRIPT.md](../docs/DEMO_SCRIPT.md).

1. Start PostgreSQL (`pgvector/pgvector:pg16`), backend (`uvicorn backend.main:app --port 8000`), and frontend (`npm run dev`).
2. Open `http://localhost:5173` (Command Center) and click **START NEW INVESTIGATION**.
3. Run **`Primary Demo: Upstream Schema Change Failure (customer_segment -> customer_tier)`**.
4. Inspect **Investigation Workspace** (10/10 agents, SHA-256 provenance), **Incident Time Machine**, **Evidence DNA**, **Hypothesis Tournament**, **Failure Propagation Map**, and **Root Cause Analysis**.
5. Run False Alarm, Conflicting Evidence (`INCONCLUSIVE`), and Prompt Injection (`[NEUTRALIZED_INJECTION]`) safety demonstrations.
6. Inspect **Remediation Advisor** (12 fields, `execution_permitted=false`), download JSON/Markdown/PDF in **Approval Center**, record `APPROVE`, and verify `executed_remediation=false` in **Audit Center**.
