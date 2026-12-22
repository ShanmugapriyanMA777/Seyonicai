# SEYONEX AI — System & Multi-Agent Architecture

## 1. System Architecture Diagram

```mermaid
flowchart LR
    SIG["Inbound Abnormal Signal\n[SIMULATED or READ-ONLY]"] --> API["FastAPI REST + WebSocket Hub"]
    API --> SEC["Security & Prompt-Injection\nQuarantine Layer"]
    SEC --> LG["LangGraph Orchestrator\n(Typed InvestigationState)"]

    subgraph Tools["Allowlisted Read-Only Tool Registry"]
        T1["query_logs_readonly"]
        T2["query_metrics_readonly"]
        T3["query_traces_readonly"]
        T4["inspect_config_readonly"]
        T5["inspect_deployments_readonly"]
        T6["inspect_service_dependencies_readonly"]
        T7["search_historical_incidents_readonly"]
        T8["execute_select_query_readonly"]
    end

    LG <--> Tools
    Tools --> CONN["Extensible Read-Only Connectors\n(Prometheus / OpenSearch / OTel / GCP / Simulator)"]
    LG --> DB["PostgreSQL / SQLite\n19 Normalized Tables"]
    LG --> UI["15-Page React JS Command Center\n(Deep Navy + Electric Cyan)"]
    UI -- "APPROVE / REJECT / MORE_INFO\n(executed_remediation = 0)" --> API
```

## 2. Multi-Agent LangGraph Workflow (Agents 01–10)

```mermaid
flowchart TD
    A1["Agent 01: Signal Observer\nNormalize & Quarantine"] --> A2["Agent 02: Incident Detector\nZ-Score + IsolationForest"]
    A2 --> A3["Agent 03: Hypothesis Generator\nCompeting Causes"]
    A3 --> A4["Agent 04: Evidence Investigator\n6 Read-Only Tools"]
    A4 --> A5["Agent 05: Timeline Reconstructor\nIncident Time Machine"]
    A5 --> A6["Agent 06: Dependency Analyst\nConfirmed vs Inferred Edges"]
    A6 --> A7["Agent 07: Root Cause Intelligence\nHypothesis Tournament + Calibrated Confidence"]
    A7 --> A8["Agent 08: Evidence Validator\nCitation & Sufficiency Gate"]

    A8 -- "NEEDS_MORE_EVIDENCE\n(retry <= max_retries)" --> A4
    A8 -- "LEVEL_01 Only" --> END1["Level 01 Diagnosis Report"]
    A8 -- "LEVEL_02" --> A9["Agent 09: Remediation Advisor\nRisks, Validation & Rollback"]
    A9 --> A10["Agent 10: Approval Package Generator\nJSON + Markdown (No Execution)"]
    A10 --> END2["Human Decision Gate"]
```
