"""Agent 10: Generate Section-13 compliant Approval Package JSON and Markdown Report."""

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
    """Build complete approval_package.json and approval_report.md with execution_permitted=false."""
    settings = get_settings()
    now_iso = datetime.now(timezone.utc).isoformat()
    affected_services = remediation_advisory.get("affected_components") or normalized_signal.get(
        "affected_services", [normalized_signal.get("service_name", "unknown")]
    )
    cited_ids = set(diagnosis.get("cited_evidence_ids", []))
    contradictory_ids = set(diagnosis.get("contradictory_evidence_ids", []))

    evidence_refs = [
        {
            "evidence_id": ev["evidence_id"],
            "source_type": ev["source_type"],
            "source_name": ev["source_name"],
            "reference_id": ev["reference_id"],
            "content_hash": ev.get("content_hash", ""),
            "collection_method": ev.get("collection_method", "read_only_tool"),
            "trust_classification": ev.get("trust_classification", "UNTRUSTED_SIMULATED_TELEMETRY"),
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
            "content_hash": ev.get("content_hash", ""),
            "summary": ev["summary"],
        }
        for ev in evidence_records
        if ev["evidence_id"] in contradictory_ids or ev.get("relevance") == "contradictory"
    ]

    initial_status = (
        "MORE_EVIDENCE_REQUIRED"
        if diagnosis.get("status") == "INCONCLUSIVE"
        else "PENDING_HUMAN_APPROVAL"
    )

    package_json: Dict[str, Any] = {
        "package_id": package_id,
        "package_version": package_version,
        "incident_id": incident_id,
        "investigation_id": investigation_id,
        "status": initial_status,
        "severity": severity,
        "failure_domain": failure_domain.upper(),
        "failure_classification": failure_domain,
        "incident_summary": normalized_signal.get("title", "Incident Investigation"),
        "affected_services": affected_services,
        "root_cause": {
            "status": diagnosis.get("status", "INCONCLUSIVE"),
            "description": diagnosis.get("probable_root_cause", "INCONCLUSIVE"),
            "confidence": confidence_assessment.get("overall_score", 0.0),
            "confidence_classification": confidence_assessment.get("classification", "INCONCLUSIVE"),
            "evidence_ids": list(diagnosis.get("cited_evidence_ids", [])),
            "causal_chain": diagnosis.get("causal_chain", []),
        },
        "probable_root_cause": diagnosis.get("probable_root_cause", "INCONCLUSIVE"),
        "causal_explanation": diagnosis.get("causal_explanation", ""),
        "diagnosis_status": diagnosis.get("status", "INCONCLUSIVE"),
        "recommended_action": {
            "description": remediation_advisory.get("recommended_action", remediation_advisory.get("recommendation", "")),
            "technical_explanation": remediation_advisory.get("technical_explanation", ""),
            "preconditions": remediation_advisory.get("preconditions", []),
            "execution_permitted": False,
        },
        "remediation_recommendation": remediation_advisory.get("recommended_action", remediation_advisory.get("recommendation", "")),
        "risks": remediation_advisory.get("potential_risks", remediation_advisory.get("technical_risks", [])),
        "technical_risks": remediation_advisory.get("potential_risks", remediation_advisory.get("technical_risks", [])),
        "risk_severity": remediation_advisory.get("risk_severity", "MEDIUM"),
        "expected_impact": remediation_advisory.get("expected_impact", []),
        "expected_outcome": remediation_advisory.get("expected_outcome", ""),
        "business_impact": remediation_advisory.get("business_impact", ""),
        "prerequisites": remediation_advisory.get("preconditions", remediation_advisory.get("prerequisites", [])),
        "validation_plan": remediation_advisory.get("validation_plan", remediation_advisory.get("validation_procedure", [])),
        "validation_procedure": remediation_advisory.get("validation_plan", remediation_advisory.get("validation_procedure", [])),
        "success_criteria": remediation_advisory.get("success_criteria", []),
        "rollback_plan": remediation_advisory.get("rollback_plan", remediation_advisory.get("rollback_procedure", [])),
        "rollback_procedure": remediation_advisory.get("rollback_plan", remediation_advisory.get("rollback_procedure", [])),
        "rollback_triggers": remediation_advisory.get("rollback_triggers", []),
        "missing_information": remediation_advisory.get("missing_information", diagnosis.get("missing_information", [])),
        "evidence_references": evidence_refs,
        "contradictory_evidence": contradictory_refs,
        "confidence_assessment": confidence_assessment,
        "approval": {
            "status": initial_status,
            "reviewer": None,
            "decision": None,
            "timestamp": None,
            "comments": None,
        },
        "human_approval_requirement": {
            "required": True,
            "allowed_decisions": ["APPROVE", "REJECT", "REQUEST_MORE_INVESTIGATION"],
            "auto_execution_permitted": False,
            "advisory_notice": "SEYONEX AI is strictly read-only. Approval records human authorization only and never executes remediation.",
        },
        "execution_permitted": False,
        "model_identifier": settings.MODEL_IDENTIFIER,
        "model_version": settings.MODEL_VERSION,
        "prompt_version": settings.PROMPT_VERSION,
        "tool_call_records": {
            "total_read_only_tool_calls": tool_calls_count,
            "access_mode": "READ_ONLY",
            "reasoning_steps": len(reasoning_trace),
        },
        "investigation_timestamp": now_iso,
        "data_origin": "SIMULATED" if "SIMULATED" in str(normalized_signal.get("source", "")) else "READ_ONLY_CONNECTOR",
        "team": f"{settings.TEAM_NAME} ({', '.join(settings.TEAM_MEMBERS)})",
    }

    md_lines = [
        f"# SEYONEX AI — Incident Remediation Approval Report (`{package_id}`)",
        f"*{settings.APP_TAGLINE}*",
        "",
        "> **ADVISORY NOTICE:** SEYONEX AI is a strictly read-only advisory system (`execution_permitted = false`). Recording `APPROVE` authorizes human engineers only and NEVER executes remediation.",
        "",
        "## 1. Incident Overview",
        f"- **Incident ID:** `{incident_id}`",
        f"- **Investigation ID:** `{investigation_id}`",
        f"- **Package Status:** `{initial_status}` (`v{package_version}`)",
        f"- **Incident Summary:** {package_json['incident_summary']}",
        f"- **Failure Domain:** `{failure_domain}`",
        f"- **Severity:** `{severity}`",
        f"- **Affected Components:** {', '.join(f'`{s}`' for s in affected_services)}",
        f"- **Investigation Timestamp:** `{now_iso}`",
        "",
        "## 2. Root Cause Intelligence & Confidence",
        f"- **Diagnosis Status:** `{package_json['diagnosis_status']}`",
        f"- **Probable Root Cause:** {package_json['probable_root_cause']}",
        f"- **Causal Explanation:** {package_json['causal_explanation']}",
        f"- **Calibrated Confidence:** `{confidence_assessment.get('overall_score', 0.0)}` (`{confidence_assessment.get('classification', 'INCONCLUSIVE')}`)",
        "",
        "### Causal Chain",
        *[
            f"- Step {c['step']} (**{c['stage']}**): {c['detail']} (`{c['evidence_id']}`)"
            for c in (diagnosis.get("causal_chain") or [])
        ],
        "",
        "## 3. Verified Evidence Provenance",
    ]
    if evidence_refs:
        for ref in evidence_refs:
            md_lines.append(
                f"- **`{ref['evidence_id']}`** (`{ref['source_type']}` | ref `{ref['reference_id']}` | sha256 `{ref['content_hash'][:12]}...` | `{ref['timestamp']}`): {ref['summary']}"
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
        "## 5. Remediation Recommendation (`execution_permitted = false`)",
        f"- **Recommended Action:** {package_json['remediation_recommendation']}",
        f"- **Technical Explanation:** {package_json['recommended_action']['technical_explanation']}",
        f"- **Risk Severity:** `{package_json['risk_severity']}`",
        f"- **Business Impact:** {package_json['business_impact']}",
        "",
        "### Expected Impact",
        *[f"- {imp}" for imp in package_json["expected_impact"]],
        "",
        "### Potential Risks",
        *[f"- {r}" for r in package_json["risks"]],
        "",
        "### Preconditions",
        *[f"- {p}" for p in package_json["prerequisites"]],
        "",
        "### Validation Plan & Success Criteria",
        *[f"- {v}" for v in package_json["validation_plan"]],
        *[f"- **Success Criterion:** {sc}" for sc in package_json["success_criteria"]],
        "",
        "### Rollback Plan & Triggers",
        *[f"- {rb}" for rb in package_json["rollback_plan"]],
        *[f"- **Rollback Trigger:** {rt}" for rt in package_json["rollback_triggers"]],
        "",
        "## 6. Provenance, Model & Governance Metadata",
        f"- **Team:** {package_json['team']}",
        f"- **Model Identifier:** `{settings.MODEL_IDENTIFIER}` (`{settings.MODEL_VERSION}`)",
        f"- **Prompt Version:** `{settings.PROMPT_VERSION}`",
        f"- **Read-Only Tool Calls:** `{tool_calls_count}`",
        "- **Human Decision States:** `APPROVE` | `REJECT` | `REQUEST_MORE_INVESTIGATION`",
    ])

    return {
        "package_json": package_json,
        "report_markdown": "\n".join(md_lines),
    }
