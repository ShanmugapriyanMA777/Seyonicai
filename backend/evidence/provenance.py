"""Evidence provenance builder and citation integrity verifier."""

from datetime import datetime, timezone
from typing import Any, Dict, List


def build_evidence_record(
    index: int,
    incident_id: str,
    source_type: str,
    source_name: str,
    timestamp: str,
    reference_id: str,
    summary: str,
    relevance: str = "supporting",
    integrity_status: str = "verified",
    raw_observation: Dict[str, Any] | None = None,
    is_simulated: bool = True,
) -> Dict[str, Any]:
    """Build a Section-7 compliant EvidenceRecord strictly tied to retrieved tool output."""
    return {
        "evidence_id": f"EV-{index:03d}",
        "incident_id": incident_id,
        "source_type": source_type,
        "source_name": source_name,
        "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
        "retrieval_timestamp": datetime.now(timezone.utc).isoformat(),
        "reference_id": reference_id,
        "summary": summary,
        "relevance": relevance,
        "integrity_status": integrity_status,
        "raw_observation": raw_observation or {},
        "is_simulated": is_simulated,
    }


def verify_citations_exist(
    cited_ids: List[str], evidence_records: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Verify every cited evidence_id actually exists in retrieved evidence_records."""
    available = {ev["evidence_id"]: ev for ev in evidence_records}
    valid_ids = [eid for eid in cited_ids if eid in available]
    invalid_ids = [eid for eid in cited_ids if eid not in available]
    return {
        "all_valid": len(invalid_ids) == 0 and len(valid_ids) > 0,
        "valid_citations": valid_ids,
        "invalid_citations": invalid_ids,
    }
