# SEYONEX AI — Technical Design Document (4-Page Executive Specification)

> Canonical 4-Page Design Document is maintained in [docs/DESIGN_DOCUMENT.md](../docs/DESIGN_DOCUMENT.md).

## Summary
- **Project:** SEYONEX AI — Autonomous Incident Intelligence & Remediation Advisory System
- **Tagline:** *"From Signal to Root Cause. From Diagnosis to Approved Action."*
- **Team:** SEYONIC (`KIRUTHIKA S`, `SHANMUGAPRIYAN M A`)
- **Orchestration:** 10 standalone LangGraph agents (`backend/agents/*.py`) + `NetworkX` propagation + `FAISS` hybrid vector retrieval + 28-table PostgreSQL/Alembic UUID/JSONB schema.
- **Measured Evaluation (`EVAL-33218F5AF9`, 19 Scenarios):** Precision `1.0`, Recall `1.0`, Classification Accuracy `1.0`, Root-Cause Accuracy `1.0`, Citation Correctness `1.0`, Unsupported Claim Rate `0.0`, Timeline Accuracy `1.0`, Recommendation Quality `1.0`, Approval Safety `1.0`, Calibration Error `0.0551`, Avg Latency `210.78 ms`, Security Violations `0`.
