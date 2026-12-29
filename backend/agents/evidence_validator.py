"""Agent 08: Evidence Validator — verify citations, classify hypothesis evidence statuses, and build Evidence DNA Graph."""

import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.agents.common import record_step
from backend.evidence.provenance import verify_citations_exist
from backend.orchestration.state import InvestigationState


def _build_evidence_dna_graph(
    incident_id: str,
    evidence: List[Dict[str, Any]],
    hypotheses: List[Dict[str, Any]],
    diagnosis: Dict[str, Any],
    dependency_graph: Dict[str, Any],
) -> Dict[str, Any]:
    """Construct Section-6 Feature 2 Evidence DNA Graph with typed nodes and semantic relationship edges."""
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    nodes.append({
        "id": "claim-root",
        "node_type": "root_cause_claim",
        "label": diagnosis.get("status", "INCONCLUSIVE"),
        "detail": diagnosis.get("probable_root_cause", ""),
    })

    change_ids = []
    for ev in evidence:
        eid = ev["evidence_id"]
        stype = ev.get("source_type", "evidence")
        node_type = "change" if stype in {"config", "deployment", "schema"} else (
            stype if stype in {"log", "metric", "trace"} else "evidence"
        )
        nodes.append({
            "id": f"ev-{eid}",
            "node_type": node_type,
            "evidence_id": eid,
            "label": f"{eid} [{stype.upper()}]",
            "detail": ev.get("summary", ""),
            "reference_id": ev.get("reference_id", ""),
            "content_hash": ev.get("content_hash", ""),
            "relevance": ev.get("relevance", "supporting"),
        })
        if stype in {"config", "deployment", "schema"}:
            change_ids.append(eid)

    # Precedes edges from changes to logs/metrics
    for cid in change_ids:
        for ev in evidence:
            if ev.get("source_type") in {"log", "metric"}:
                edges.append({
                    "source": f"ev-{cid}",
                    "target": f"ev-{ev['evidence_id']}",
                    "edge_type": "precedes",
                })

    for hyp in hypotheses:
        hid = hyp["hypothesis_id"]
        nodes.append({
            "id": f"hyp-{hid}",
            "node_type": "hypothesis",
            "label": f"#{hyp.get('rank')} {hyp.get('title', '')[:44]}",
            "evidence_status": hyp.get("evidence_status", "INSUFFICIENT_EVIDENCE"),
            "confidence_score": hyp.get("confidence_score", 0.0),
        })
        for eid in hyp.get("supporting_evidence_ids", []):
            if any(e["evidence_id"] == eid for e in evidence):
                edges.append({
                    "source": f"ev-{eid}",
                    "target": f"hyp-{hid}",
                    "edge_type": "supports",
                })
        for eid in hyp.get("contradictory_evidence_ids", []):
            if any(e["evidence_id"] == eid for e in evidence):
                edges.append({
                    "source": f"ev-{eid}",
                    "target": f"hyp-{hid}",
                    "edge_type": "contradicts",
                })
        if hyp.get("status") == "selected":
            edges.append({
                "source": f"hyp-{hid}",
                "target": "claim-root",
                "edge_type": "correlates",
            })

    if dependency_graph.get("suspected_origin"):
        nodes.append({
            "id": "dep-origin",
            "node_type": "dependency",
            "label": dependency_graph["suspected_origin"],
        })
        edges.append({
            "source": "claim-root",
            "target": "dep-origin",
            "edge_type": "depends_on",
        })

    return {"incident_id": incident_id, "nodes": nodes, "edges": edges}


def agent_08_evidence_validator(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Verify every root-cause claim cites valid retrieved evidence; classify hypotheses; gate INCONCLUSIVE."""
    t0 = time.perf_counter()
    diagnosis = dict(state.get("root_cause_diagnosis") or {})
    evidence = list(state.get("evidence_records", []))
    hypotheses = list(state.get("hypotheses", []))
    confidence = dict(state.get("confidence_assessment") or {})
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 2)

    cited_ids = diagnosis.get("cited_evidence_ids", [])
    citation_check = verify_citations_exist(cited_ids, evidence)
    contradictory = [e for e in evidence if e.get("relevance") == "contradictory"]
    supporting = [e for e in evidence if e.get("relevance") == "supporting"]

    # Classify every hypothesis with explicit Section 4 evidence_status
    for hyp in hypotheses:
        sup_cnt = len(hyp.get("supporting_evidence_ids", []))
        con_cnt = len(hyp.get("contradictory_evidence_ids", []))
        if not state.get("is_genuine_incident", True) and hyp.get("focus_modality") == "null_hypothesis":
            hyp["evidence_status"] = "SUPPORTED"
        elif con_cnt >= 2 or (con_cnt > sup_cnt and sup_cnt > 0):
            hyp["evidence_status"] = "CONTRADICTED"
        elif diagnosis.get("status") == "INCONCLUSIVE" and hyp.get("rank") == 1:
            hyp["evidence_status"] = "INCONCLUSIVE"
        elif sup_cnt >= 2 and con_cnt == 0:
            hyp["evidence_status"] = "SUPPORTED"
        elif sup_cnt >= 2 and con_cnt == 1 and hyp.get("confidence_score", 0.0) >= 0.55:
            hyp["evidence_status"] = "SUPPORTED"
        else:
            hyp["evidence_status"] = "INSUFFICIENT_EVIDENCE"

    if not state.get("is_genuine_incident", True):
        validation_status = "FALSE_ALARM"
        notes = "Validated as benign operational variance / false alarm with no error corroboration."
    elif citation_check["invalid_citations"]:
        diagnosis["cited_evidence_ids"] = citation_check["valid_citations"]
        diagnosis["status"] = "INCONCLUSIVE"
        diagnosis["probable_root_cause"] = "INCONCLUSIVE – ADDITIONAL EVIDENCE REQUIRED: Unsupported citations were rejected by Evidence Validator."
        validation_status = "INCONCLUSIVE"
        notes = f"Rejected invalid/fabricated citations: {citation_check['invalid_citations']}."
    elif diagnosis.get("status") == "INCONCLUSIVE" or len(supporting) < 2 or confidence.get("classification") == "INCONCLUSIVE":
        if retry_count < max_retries and len(supporting) == 1 and not state.get("missing_sources"):
            validation_status = "NEEDS_MORE_EVIDENCE"
            notes = "Insufficient corroboration; triggering bounded re-investigation."
        else:
            diagnosis["status"] = "INCONCLUSIVE"
            if not str(diagnosis.get("probable_root_cause", "")).startswith("INCONCLUSIVE"):
                diagnosis["probable_root_cause"] = (
                    f"INCONCLUSIVE – ADDITIONAL EVIDENCE REQUIRED: {diagnosis.get('probable_root_cause', '')}"
                )
            validation_status = "INCONCLUSIVE"
            notes = (
                "Insufficient or conflicting multi-modal evidence; returning INCONCLUSIVE – ADDITIONAL EVIDENCE REQUIRED "
                "rather than fabricating certainty."
            )
    else:
        validation_status = "VALIDATED"
        notes = (
            f"All {len(citation_check['valid_citations'])} factual citations verified (SHA-256 hash verified={citation_check['hash_verified']}); "
            f"{len(contradictory)} contradictory item(s) accounted for."
        )

    validation_result = {
        "status": validation_status,
        "citation_integrity": citation_check,
        "supporting_count": len(supporting),
        "contradictory_count": len(contradictory),
        "unsupported_claims_rejected": len(citation_check["invalid_citations"]),
        "notes": notes,
    }

    dna_graph = _build_evidence_dna_graph(
        incident_id=state["incident_id"],
        evidence=evidence,
        hypotheses=hypotheses,
        diagnosis=diagnosis,
        dependency_graph=state.get("dependency_graph") or {},
    )

    updates = record_step(
        state,
        agent_name="Agent 08: Evidence Validator",
        step_order=8,
        started=t0,
        input_summary=f"Diagnosis status={diagnosis.get('status')}, cited={len(cited_ids)}",
        output_summary=f"Validation={validation_status}; {notes}",
        reasoning_note=notes,
        tokens_used=135,
    )
    updates["hypotheses"] = hypotheses
    updates["root_cause_diagnosis"] = diagnosis
    updates["validation_result"] = validation_result
    updates["evidence_dna_graph"] = dna_graph
    if validation_status == "NEEDS_MORE_EVIDENCE":
        updates["retry_count"] = retry_count + 1
    return updates
