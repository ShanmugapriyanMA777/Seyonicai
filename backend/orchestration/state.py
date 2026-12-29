"""Shared typed investigation state for LangGraph multi-agent orchestration."""

from typing import Any, Dict, List, TypedDict


class InvestigationState(TypedDict, total=False):
    incident_id: str
    investigation_id: str
    level: str  # LEVEL_01 | LEVEL_02
    actor: str
    is_simulated: bool

    # Input & Observation (Agent 01)
    raw_signal: Dict[str, Any]
    normalized_signal: Dict[str, Any]

    # Detection & Classification (Agent 02)
    anomaly_assessment: Dict[str, Any]
    detection_result: Dict[str, Any]
    is_genuine_incident: bool
    classification: str
    failure_domain: str
    severity: str

    # Hypotheses & Evidence (Agents 03 & 04)
    hypotheses: List[Dict[str, Any]]
    evidence_records: List[Dict[str, Any]]
    missing_sources: List[str]
    missing_information: List[str]
    vector_retrieval_matches: List[Dict[str, Any]]

    # Timeline & Dependency (Agents 05 & 06)
    timeline_events: List[Dict[str, Any]]
    dependency_graph: Dict[str, Any]

    # Root Cause & Validation (Agents 07 & 08)
    root_cause_diagnosis: Dict[str, Any]
    confidence_assessment: Dict[str, Any]
    validation_result: Dict[str, Any]  # status: VALIDATED | NEEDS_MORE_EVIDENCE | INCONCLUSIVE | FALSE_ALARM
    evidence_dna_graph: Dict[str, Any]

    # Level 02 Advisory & Approval (Agents 09 & 10)
    remediation_options: List[Dict[str, Any]]
    remediation_advisory: Dict[str, Any]
    selected_recommendation: Dict[str, Any]
    risk_assessment: Dict[str, Any]
    impact_assessment: Dict[str, Any]
    validation_plan: Dict[str, Any]
    rollback_plan: Dict[str, Any]
    approval_package_json: Dict[str, Any]
    approval_report_markdown: str
    approval_status: str

    # Orchestration telemetry & audit
    current_agent: str
    retry_count: int
    max_retries: int
    tool_calls_count: int
    tokens_used: int
    agent_executions: List[Dict[str, Any]]
    reasoning_trace: List[Dict[str, Any]]
    audit_events: List[Dict[str, Any]]
    errors: List[str]
