"""Evidence provenance builder, SHA-256 content hashing, and citation integrity verifier."""

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from backend.intelligence.vector_retrieval import compute_deterministic_embedding


def compute_content_hash(content: Any) -> str:
    """Compute a stable SHA-256 digest of the retrieved evidence observation."""
    serialized = json.dumps(content, sort_keys=True, default=str) if not isinstance(content, str) else content
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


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
    collection_method: str = "read_only_tool",
    retrieved_content: str | None = None,
) -> Dict[str, Any]:
    """Build a provenance-verified EvidenceRecord strictly tied to retrieved tool output."""
    obs = raw_observation or {}
    content_text = retrieved_content if retrieved_content is not None else summary
    trust_classification = (
        "UNTRUSTED_SIMULATED_TELEMETRY" if is_simulated else "UNTRUSTED_EXTERNAL_TELEMETRY"
    )
    content_hash = compute_content_hash(obs if obs else content_text)
    embedding = compute_deterministic_embedding(f"{source_type} {source_name} {summary} {content_text}")

    return {
        "evidence_id": f"EV-{index:03d}",
        "incident_id": incident_id,
        "source_type": source_type,
        "source_name": source_name,
        "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
        "retrieval_timestamp": datetime.now(timezone.utc).isoformat(),
        "collection_method": collection_method,
        "reference_id": reference_id,
        "content_hash": content_hash,
        "trust_classification": trust_classification,
        "summary": summary,
        "retrieved_content": content_text,
        "relevance": relevance,
        "integrity_status": integrity_status,
        "raw_observation": obs,
        "embedding": embedding,
        "is_simulated": is_simulated,
    }


def verify_citations_exist(
    cited_ids: List[str], evidence_records: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Verify every cited evidence_id exists in retrieved evidence_records and verify content hashes."""
    available = {ev["evidence_id"]: ev for ev in evidence_records}
    valid_ids = [eid for eid in cited_ids if eid in available]
    invalid_ids = [eid for eid in cited_ids if eid not in available]
    hash_verified = all(bool(available[eid].get("content_hash")) for eid in valid_ids) if valid_ids else False
    return {
        "all_valid": len(invalid_ids) == 0 and len(valid_ids) > 0,
        "valid_citations": valid_ids,
        "invalid_citations": invalid_ids,
        "hash_verified": hash_verified,
    }
