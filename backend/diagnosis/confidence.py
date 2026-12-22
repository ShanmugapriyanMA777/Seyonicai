"""Empirically calibrated Confidence Intelligence engine (Feature E).

Does NOT rely on LLM self-reported confidence. Computes a transparent, weighted
score from retrieved evidence quality, source diversity, temporal alignment,
statistical anomaly strength, trace correlation, dependency consistency,
historical alignment, and contradiction penalties.
"""

from typing import Any, Dict, List


FORMULA_VERSION = "confidence-calibrated-v1.0"

WEIGHTS = {
    "evidence_quality": 0.20,
    "source_reliability": 0.10,
    "temporal_consistency": 0.20,
    "metric_relationship": 0.15,
    "trace_relationship": 0.15,
    "dependency_consistency": 0.10,
    "historical_consistency": 0.10,
}


def compute_calibrated_confidence(
    evidence_records: List[Dict[str, Any]],
    anomaly_assessment: Dict[str, Any],
    timeline_events: List[Dict[str, Any]],
    dependency_graph: Dict[str, Any],
    winning_hypothesis: Dict[str, Any] | None,
    runner_up_hypothesis: Dict[str, Any] | None,
    missing_sources: List[str],
) -> Dict[str, Any]:
    """Compute multi-factor calibrated confidence and return INCONCLUSIVE when evidence is weak."""
    supporting = [ev for ev in evidence_records if ev.get("relevance") == "supporting"]
    contradictory = [ev for ev in evidence_records if ev.get("relevance") == "contradictory"]
    source_types = {ev.get("source_type") for ev in supporting}

    # 1. Evidence quality: diversity across logs/metrics/traces/config/deployment + volume
    diversity_ratio = min(1.0, len(source_types) / 4.0)
    volume_ratio = min(1.0, len(supporting) / 5.0)
    evidence_quality_score = round(0.6 * diversity_ratio + 0.4 * volume_ratio, 4)

    # 2. Source reliability: verified integrity ratio
    verified = sum(1 for ev in evidence_records if ev.get("integrity_status") == "verified")
    source_reliability_score = round(verified / max(1, len(evidence_records)), 4) if evidence_records else 0.0

    # 3. Temporal consistency: whether a change or error sequence aligns chronologically
    has_preceding_change = any(ev.get("source_type") in {"config", "deployment"} for ev in supporting)
    has_temporal_ramp = len(timeline_events) >= 3
    temporal_consistency_score = round(
        (0.55 if has_temporal_ramp else 0.2) + (0.45 if has_preceding_change else 0.15), 4
    )
    temporal_consistency_score = min(1.0, temporal_consistency_score)

    # 4. Metric relationship strength from Z-score & Isolation Forest
    z_score = float(anomaly_assessment.get("z_score", 0.0))
    is_genuine = bool(anomaly_assessment.get("is_genuine_incident", False))
    metric_relationship_score = round(min(1.0, (z_score / 8.0)) if is_genuine else 0.2, 4)

    # 5. Trace relationship score
    has_trace = any(ev.get("source_type") == "trace" for ev in supporting)
    trace_relationship_score = 0.88 if has_trace else 0.25

    # 6. Dependency consistency score
    edges = dependency_graph.get("edges", [])
    confirmed_edges = [e for e in edges if e.get("confidence_type") == "CONFIRMED"]
    dependency_consistency_score = round(min(1.0, 0.35 + 0.65 * min(1.0, len(confirmed_edges) / 2.0)), 4) if edges else 0.2

    # 7. Historical consistency
    has_history = any(ev.get("source_type") == "history" for ev in evidence_records)
    historical_consistency_score = 0.78 if has_history else 0.50

    raw_weighted = (
        WEIGHTS["evidence_quality"] * evidence_quality_score
        + WEIGHTS["source_reliability"] * source_reliability_score
        + WEIGHTS["temporal_consistency"] * temporal_consistency_score
        + WEIGHTS["metric_relationship"] * metric_relationship_score
        + WEIGHTS["trace_relationship"] * trace_relationship_score
        + WEIGHTS["dependency_consistency"] * dependency_consistency_score
        + WEIGHTS["historical_consistency"] * historical_consistency_score
    )

    # Contradiction and competition penalties
    contradiction_penalty = min(0.35, 0.12 * len(contradictory))
    margin_penalty = 0.0
    if winning_hypothesis and runner_up_hypothesis:
        gap = winning_hypothesis.get("confidence_score", 0.0) - runner_up_hypothesis.get("confidence_score", 0.0)
        if gap < 0.10:
            margin_penalty = 0.10
    missing_penalty = min(0.25, 0.06 * len(missing_sources))

    overall_score = round(max(0.0, min(0.98, raw_weighted - contradiction_penalty - margin_penalty - missing_penalty)), 4)

    uncertainty_notes: List[str] = []
    if not has_trace:
        uncertainty_notes.append("No distributed error traces retrieved for span-level confirmation.")
    if not has_preceding_change:
        uncertainty_notes.append("No preceding config/deployment change detected in window; external/environmental cause possible.")
    if missing_sources:
        uncertainty_notes.append(f"Unavailable telemetry categories: {', '.join(missing_sources)}.")
    if contradictory:
        uncertainty_notes.append(f"{len(contradictory)} contradictory evidence item(s) reduced confidence.")
    if margin_penalty > 0:
        uncertainty_notes.append("Competing hypotheses remain close in score.")

    # Empirical threshold: require >= 2 supporting records across >= 2 modalities or high score
    if len(supporting) < 2 or len(source_types) < 2 or overall_score < 0.45:
        classification = "INCONCLUSIVE"
    elif overall_score >= 0.80:
        classification = "HIGH"
    elif overall_score >= 0.62:
        classification = "MODERATE"
    else:
        classification = "LOW"

    return {
        "overall_score": overall_score,
        "classification": classification,
        "evidence_quality_score": evidence_quality_score,
        "source_reliability_score": source_reliability_score,
        "temporal_consistency_score": temporal_consistency_score,
        "metric_relationship_score": metric_relationship_score,
        "trace_relationship_score": trace_relationship_score,
        "dependency_consistency_score": dependency_consistency_score,
        "historical_consistency_score": historical_consistency_score,
        "contradiction_penalty": round(contradiction_penalty + margin_penalty + missing_penalty, 4),
        "uncertainty_notes": uncertainty_notes,
        "formula_version": FORMULA_VERSION,
        "weights": WEIGHTS,
    }
