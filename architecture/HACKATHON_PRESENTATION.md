# SEYONEX AI — Hackathon Presentation Deck Outline

## Slide 1: Title — SEYONEX AI
- **Autonomous Incident Intelligence & Remediation Advisory Platform**
- *One Abnormal Signal → Evidence-Verified Root Cause → Human-Approved Advisory*
- IITM FedEx SMART Center Hackathon: Self-Healing Platform

## Slide 2: The Operational Bottleneck
- Fragmented observability across ingestion pipelines, warehouses, microservices, IAM, and cloud quotas.
- Manual correlation across logs, metrics, traces, and commits drives high MTTR and cognitive overload.
- Blind auto-remediation is dangerous — enterprises need **autonomous intelligence with human authority**.

## Slide 3: Our Core Design Principle — Strictly Read-Only Advisory
- Zero write tools, zero shell execution, SELECT-only SQL, GET-only HTTP, prompt-injection quarantine.
- Database-enforced constraint: `executed_remediation = 0` on all human approval decisions.

## Slide 4: Multi-Agent LangGraph Architecture (Levels 01 & 02)
- 10 specialized agents operating over typed `InvestigationState` with conditional routing and validation gates.
- Hybrid ML detection (`Z-score + Rolling Avg + Scikit-learn IsolationForest`).

## Slide 5: Five Signature Intelligence Innovations
1. **Incident Time Machine** (chronological correlation vs. causation)
2. **Evidence DNA Graph** (React Flow provenance lineage)
3. **Hypothesis Tournament** (competing causes scored on supporting/contradictory/missing evidence)
4. **Failure Propagation Map** (`CONFIRMED` vs. `INFERRED` service blast radius)
5. **Calibrated Confidence Engine** (documented mathematical calibration + `INCONCLUSIVE` safety gate)

## Slide 6: Empirical Evaluation Results (`EVAL-F816727506`)
- **13 Scenarios (9 Standard + 4 Unseen):**
  - Precision: **100%** | Recall: **100%** | FPR: **0%**
  - Root-Cause Accuracy: **100%** | Citation Correctness: **100%** | Unsupported Claims: **0%**
  - Confidence Calibration Error: **0.0557** | Avg Latency: **535.74 ms** | Security Violations: **0**

## Slide 7: Live Demo & Future Roadmap
- Live walkthrough: Level 01 Unseen Incident → Evidence DNA → Hypothesis Tournament → Level 02 Approval Package → Human Decision (`executed_remediation=false`).
- Roadmap: Read-only OpenTelemetry collector streaming, pgvector historical incident similarity embeddings, and enterprise SSO/OIDC integration.
