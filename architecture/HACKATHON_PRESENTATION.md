# SEYONEX AI — Hackathon Presentation Deck Outline

## Slide 1: Title — SEYONEX AI
- **Autonomous Incident Intelligence & Remediation Advisory System**
- *"From Signal to Root Cause. From Diagnosis to Approved Action."*
- **Team SEYONIC:** `KIRUTHIKA S` & `SHANMUGAPRIYAN M A`

## Slide 2: Problem Statement
- Data platforms fail across schemas, pipelines, SQL transforms, APIs, IAM, and DB pools.
- Manual cross-tool investigation burns MTTR; blind auto-remediation threatens production safety.

## Slide 3: Strict Read-Only Safety Architecture
- 9 allowlisted `*_readonly` tools, SELECT-only SQL, GET/HEAD-only HTTP, RBAC approval guard, secret/PII masking, and prompt-injection quarantine.
- PostgreSQL `CheckConstraint` guarantees `executed_remediation = false` and `execution_permitted = false`.

## Slide 4: 10-Agent LangGraph Pipeline + Hybrid Retrieval + NetworkX
- 10 modular agents over typed `InvestigationState` with `FAISS` hybrid semantic+keyword retrieval, Scikit-learn `IsolationForest`, and `NetworkX` blast-radius analysis.

## Slide 5: Four Signature Intelligence Innovations
1. **Incident Time Machine** (chronological reconstruction vs causation)
2. **Evidence DNA Graph** (React Flow lineage with SHA-256 provenance)
3. **Hypothesis Tournament** (`SUPPORTED` / `CONTRADICTED` / `INSUFFICIENT_EVIDENCE` / `INCONCLUSIVE`)
4. **Failure Propagation Map** (`SUSPECTED_ORIGIN`, `CONFIRMED_FAILURE`, `DOWNSTREAM_AFFECTED`, `HEALTHY`, `UNKNOWN`)

## Slide 6: Empirical Evaluation Results (`EVAL-33218F5AF9`)
- **19 Scenarios (15 Standard + 4 Unseen):**
  - Precision: **100%** | Recall: **100%** | FPR: **0%**
  - Domain Classification & Root-Cause Accuracy: **100%**
  - Citation Correctness: **100%** | Unsupported Claims: **0%**
  - Timeline, Recommendation Quality & Approval Safety: **100%**
  - Confidence Calibration Error: **0.0551** | Avg Latency: **210.78 ms** | Security Violations: **0**

## Slide 7: Primary Live Demo (`customer_segment -> customer_tier`)
- End-to-end walkthrough from Incident Intake → Root Cause Causal Chain → 12-Field Advisory → JSON/Markdown/PDF Approval Package → Human Audit Record.
