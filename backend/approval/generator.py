"""Agent 10: Generate JSON Approval Package and Markdown Approval Report (Section 9)."""

from datetime import datetime, timezone
from typing import Any, Dict, List

from backend.config import get_settings


def build_approval_package(
    package_id: str,
    incident_id: str,
    investigation_id: str,
    normalized_signal: Dict[str, Any],
    failure_domain: str,
    severity: str,
    diagnosis: Dict[str, Any],
    evidence_records: List[Dict[str, Any]],
    confidence_assessment: Dict[str, Any],
    remediation_advisory: Dict[str, Any],
    tool_calls_count: int,
    reasoning_trace: List[Dict[str, Any]],
    package_version: int = 1,
) -> Dict[str, Any]:
    """Build complete Section-9 compliant approval_package.json and approval_report.md."""
    settings = get_settings()
    now_iso = datetime.now(timezone.utc).isoformat()
    affected_services = normalized_signal.get("affected_services", [normalized_signal.get("service_name", "unknown")])
    cited_ids = set(diagnosis.get("cited_evidence_ids", []))
    contradictory_ids = set(diagnosis.get("contradictory_evidence_ids", []))

    evidence_refs = [
        {
            "evidence_id": ev["evidence_id"],
            "source_type": ev["source_type"],
            "source_name": ev["source_name"],
            "reference_id": ev["reference_id"],
            "timestamp": ev["timestamp"],
            "summary": ev["summary"],
            "relevance": ev["relevance"],
            "integrity_status": ev["integrity_status"],
        }
        for ev in evidence_records
        if ev["evidence_id"] in cited_ids or ev.get("relevance") == "supporting"
    ]
    contradictory_refs = [
        {
            "evidence_id": ev["evidence_id"],
            "source_name": ev["source_name"],
            "reference_id": ev["reference_id"],
            "summary": ev["summary"],
        }
        for ev in evidence_records
        if ev["evidence_id"] in contradictory_ids or ev.get("relevance") == "contradictory"
    ]

    package_json: Dict[str, Any] = {
        "package_id": package_id,
        "package_version": package_version,
        "incident_id": incident_id,
        "investigation_id": investigation_id,
        "incident_summary": normalized_signal.get("title", "Incident Investigation"),
        "failure_classification": failure_domain,
        "severity": severity,
        "affected_services": affected_services,
        "probable_root_cause": diagnosis.get("probable_root_cause", "INCONCLUSIVE"),
        "causal_explanation": diagnosis.get("causal_explanation", ""),
        "diagnosis_status": diagnosis.get("status", "INCONCLUSIVE"),
        "evidence_references": evidence_refs,
        "contradictory_evidence": contradictory_refs,
        "confidence_assessment": confidence_assessment,
        "missing_information": diagnosis.get("missing_information", []),
        "remediation_recommendation": remediation_advisory.get("recommendation", ""),
        "expected_outcome": remediation_advisory.get("expected_outcome", ""),
        "technical_risks": remediation_advisory.get("technical_risks", []),
        "business_impact": remediation_advisory.get("business_impact", ""),
        "prerequisites": remediation_advisory.get("prerequisites", []),
        "validation_procedure": remediation_advisory.get("validation_procedure", []),
        "rollback_procedure": remediation_advisory.get("rollback_procedure", []),
        "human_approval_requirement": {
            "required": True,
            "allowed_decisions": ["APPROVE", "REJECT", "REQUEST_MORE_INVESTIGATION"],
            "auto_execution_permitted": False,
            "advisory_notice": "SEYONEX AI is strictly read-only. Approval records human authorization only and never executes remediation.",
        },
        "model_identifier": settings.MODEL_IDENTIFIER,
        "model_version": settings.MODEL_VERSION,
        "prompt_version": settings.PROMPT_VERSION,
        "tool_call_records": {
            "total_read_only_tool_calls": tool_calls_count,
            "access_mode": "READ_ONLY",
            "reasoning_steps": len(reasoning_trace),
        },
        "investigation_timestamp": now_iso,
        "data_origin": "SIMULATED" if normalized_signal.get("source", "").find("SIMULATED") >= 0 else "READ_ONLY_CONNECTOR",
    }

    md_lines = [
        f"# SEYONEX AI — Incident Remediation Approval Report (`{package_id}`)",
        "",
        "> **ADVISORY NOTICE:** SEYONEX AI is a strictly read-only advisory system. Recording `APPROVE` authorizes human operators only and NEVER triggers automated remediation.",
        "",
        "## 1. Incident Overview",
        f"- **Incident ID:** `{incident_id}`",
        f"- **Investigation ID:** `{investigation_id}`",
        f"- **Package Version:** `v{package_version}`",
        f"- **Incident Summary:** {package_json['incident_summary']}",
        f"- **Failure Classification:** `{failure_domain}`",
        f"- **Severity:** `{severity}`",
        f"- **Affected Services:** {', '.join(f'`{s}`' for s in affected_services)}",
        f"- **Investigation Timestamp:** `{now_iso}`",
        "",
        "## 2. Root Cause Intelligence & Confidence",
        f"- **Diagnosis Status:** `{package_json['diagnosis_status']}`",
        f"- **Probable Root Cause:** {package_json['probable_root_cause']}",
        f"- **Causal Explanation:** {package_json['causal_explanation']}",
        f"- **Calibrated Confidence:** `{confidence_assessment.get('overall_score', 0.0)}` (`{confidence_assessment.get('classification', 'INCONCLUSIVE')}`)",
        "",
        "## 3. Verified Evidence Provenance",
    ]
    if evidence_refs:
        for ref in evidence_refs:
            md_lines.append(
                f"- **`{ref['evidence_id']}`** (`{ref['source_type']}` | ref `{ref['reference_id']}` | `{ref['timestamp']}`): {ref['summary']}"
            )
    else:
        md_lines.append("- *No supporting evidence retrieved.*")

    md_lines.extend(["", "## 4. Contradictory Evidence & Missing Information"])
    if contradictory_refs:
        for cref in contradictory_refs:
            md_lines.append(f"- **`{cref['evidence_id']}`** (contradictory): {cref['summary']}")
    else:
        md_lines.append("- Contradictory evidence: None observed.")
    if package_json["missing_information"]:
        md_lines.append(f"- Missing information: {', '.join(package_json['missing_information'])}")
    else:
        md_lines.append("- Missing information: None reported.")

    md_lines.extend([
        "",
        "## 5. Remediation Recommendation (Advisory Only)",
        f"- **Recommended Action:** {package_json['remediation_recommendation']}",
        f"- **Expected Outcome:** {package_json['expected_outcome']}",
        f"- **Business Impact:** {package_json['business_impact']}",
        "",
        "### Technical Risks",
        *[f"- {r}" for r in package_json["technical_risks"]],
        "",
        "### Prerequisites",
        *[f"- {p}" for p in package_json["prerequisites"]],
        "",
        "### Validation Procedure",
        *[f"- {v}" for v in package_json["validation_procedure"]],
        "",
        "### Rollback Procedure",
        *[f"- {rb}" for rb in package_json["rollback_procedure"]],
        "",
        "## 6. Provenance, Model & Tool Metadata",
        f"- **Model Identifier:** `{settings.MODEL_IDENTIFIER}` (`{settings.MODEL_VERSION}`)",
        f"- **Prompt Version:** `{settings.PROMPT_VERSION}`",
        f"- **Read-Only Tool Calls:** `{tool_calls_count}`",
        "- **Human Decision States:** `APPROVE` | `REJECT` | `REQUEST_MORE_INVESTIGATION`",
    ])

    return {
        "package_json": package_json,
        "report_markdown": "\n".join(md_lines),
    }
