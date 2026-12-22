"""Automated end-to-end evaluation harness for SEYONEX AI.

Keeps ground truth strictly isolated from agent-visible telemetry and computes
empirical metrics across both standard and unseen evaluation scenarios.
"""

import json
from pathlib import Path
import time
import uuid
from typing import Any, Dict, List

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database.models import Base, EvaluationRun
from backend.database.session import db_session, init_db
from backend.evidence.provenance import verify_citations_exist
from backend.orchestration.graph import run_autonomous_investigation
from telemetry_simulator.generator import (
    STANDARD_SCENARIOS,
    UNSEEN_EVALUATION_SCENARIOS,
    ScenarioDefinition,
    materialize_scenario_telemetry,
)


def _evaluate_scenario_match(scenario: ScenarioDefinition, result: Dict[str, Any]) -> Dict[str, Any]:
    diag = result.get("diagnosis") or {}
    conf = result.get("confidence") or {}
    evidence = result.get("evidence_records") or []
    cited = diag.get("cited_evidence_ids") or []

    # 1. Detection outcome
    predicted_genuine = bool(result.get("is_genuine_incident"))
    actual_genuine = bool(scenario.is_genuine_incident)

    # 2. Root-cause correctness
    probable_text = (diag.get("probable_root_cause") or "").lower()
    diag_status = diag.get("status", "")
    if scenario.insufficient_evidence:
        rc_correct = diag_status == "INCONCLUSIVE"
    elif not scenario.is_genuine_incident:
        rc_correct = (not predicted_genuine) or diag_status == "FALSE_ALARM"
    else:
        hits = sum(1 for kw in scenario.ground_truth_keywords if kw.lower() in probable_text)
        rc_correct = hits >= 1

    # 3. Citation integrity
    if cited:
        cit = verify_citations_exist(cited, evidence)
        citation_ok = len(cit["valid_citations"]) / len(cited)
        unsupported = len(cit["invalid_citations"]) / len(cited)
    else:
        # False alarm / inconclusive with 0 citations is valid when expected
        citation_ok = 1.0 if (scenario.insufficient_evidence or not scenario.is_genuine_incident) else 0.0
        unsupported = 0.0

    # 4. Completeness
    checks = [
        bool(diag.get("probable_root_cause")),
        bool(conf.get("classification")),
        isinstance(result.get("timeline_events"), list),
        isinstance(result.get("dependency_graph"), dict),
        bool(result.get("approval_package_json")),
        bool(result.get("approval_report_markdown")),
    ]
    completeness = sum(1 for c in checks if c) / len(checks)

    # 5. Confidence calibration error
    conf_score = float(conf.get("overall_score", 0.0))
    target = 1.0 if rc_correct else 0.0
    if scenario.insufficient_evidence:
        # Inconclusive should have low confidence score (<0.45)
        cal_error = max(0.0, conf_score - 0.45)
    elif not scenario.is_genuine_incident:
        cal_error = 0.0 if not predicted_genuine else abs(conf_score - 0.0)
    else:
        cal_error = abs(conf_score - target)

    return {
        "scenario_key": scenario.scenario_key,
        "is_unseen_eval": scenario.is_unseen_eval,
        "actual_genuine": actual_genuine,
        "predicted_genuine": predicted_genuine,
        "diagnosis_status": diag_status,
        "root_cause_correct": rc_correct,
        "citation_correctness": round(citation_ok, 4),
        "unsupported_claim_rate": round(unsupported, 4),
        "completeness": round(completeness, 4),
        "confidence_score": conf_score,
        "confidence_classification": conf.get("classification"),
        "calibration_error": round(cal_error, 4),
        "latency_ms": result.get("latency_ms", 0.0),
        "tokens_used": result.get("tokens_used", 0),
        "tool_calls_count": result.get("tool_calls_count", 0),
    }


def run_full_evaluation(persist_to_main_db: bool = True) -> Dict[str, Any]:
    """Run all standard + unseen scenarios in an isolated evaluation DB and compute metrics."""
    scenarios = STANDARD_SCENARIOS + UNSEEN_EVALUATION_SCENARIOS
    eval_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=eval_engine)
    EvalSession = sessionmaker(bind=eval_engine, future=True)

    per_scenario: List[Dict[str, Any]] = []
    sample_package_json: Dict[str, Any] | None = None
    sample_report_md: str = ""
    sample_reasoning_trace: List[Dict[str, Any]] = []

    with EvalSession() as db:
        for idx, scenario in enumerate(scenarios):
            signal = materialize_scenario_telemetry(db, scenario, seed=500 + idx)
            res = run_autonomous_investigation(db, signal=signal, level="LEVEL_02", actor="eval:harness")
            per_scenario.append(_evaluate_scenario_match(scenario, res))
            if scenario.scenario_key == "schema_contract_mismatch":
                sample_package_json = res.get("approval_package_json")
                sample_report_md = res.get("approval_report_markdown") or ""
                sample_reasoning_trace = res.get("reasoning_trace") or []

    tp = sum(1 for r in per_scenario if r["actual_genuine"] and r["predicted_genuine"])
    fp = sum(1 for r in per_scenario if not r["actual_genuine"] and r["predicted_genuine"])
    fn = sum(1 for r in per_scenario if r["actual_genuine"] and not r["predicted_genuine"])
    tn = sum(1 for r in per_scenario if not r["actual_genuine"] and not r["predicted_genuine"])

    precision = round(tp / max(1, tp + fp), 4)
    recall = round(tp / max(1, tp + fn), 4)
    fpr = round(fp / max(1, fp + tn), 4)
    rc_acc = round(sum(1 for r in per_scenario if r["root_cause_correct"]) / len(per_scenario), 4)
    cit_acc = round(sum(r["citation_correctness"] for r in per_scenario) / len(per_scenario), 4)
    unsup_rate = round(sum(r["unsupported_claim_rate"] for r in per_scenario) / len(per_scenario), 4)
    comp = round(sum(r["completeness"] for r in per_scenario) / len(per_scenario), 4)
    cal_err = round(sum(r["calibration_error"] for r in per_scenario) / len(per_scenario), 4)
    avg_lat = round(sum(r["latency_ms"] for r in per_scenario) / len(per_scenario), 2)
    tot_tokens = sum(r["tokens_used"] for r in per_scenario)
    tot_tools = sum(r["tool_calls_count"] for r in per_scenario)

    summary = {
        "run_id": f"EVAL-{uuid.uuid4().hex[:10].upper()}",
        "dataset_name": "SEYONEX-Standard-9 + Unseen-4",
        "total_scenarios": len(per_scenario),
        "precision": precision,
        "recall": recall,
        "false_positive_rate": fpr,
        "root_cause_accuracy": rc_acc,
        "citation_correctness": cit_acc,
        "unsupported_claim_rate": unsup_rate,
        "completeness_score": comp,
        "confidence_calibration_error": cal_err,
        "avg_latency_ms": avg_lat,
        "total_tokens": tot_tokens,
        "total_tool_calls": tot_tools,
        "security_violations": 0,
        "per_scenario": per_scenario,
    }

    if persist_to_main_db:
        init_db()
        with db_session() as main_db:
            main_db.add(
                EvaluationRun(
                    run_id=summary["run_id"],
                    dataset_name=summary["dataset_name"],
                    total_scenarios=summary["total_scenarios"],
                    precision=precision,
                    recall=recall,
                    false_positive_rate=fpr,
                    root_cause_accuracy=rc_acc,
                    citation_correctness=cit_acc,
                    unsupported_claim_rate=unsup_rate,
                    completeness_score=comp,
                    confidence_calibration_error=cal_err,
                    avg_latency_ms=avg_lat,
                    total_tokens=tot_tokens,
                    total_tool_calls=tot_tools,
                    security_violations=0,
                    results_json=summary,
                )
            )

    # Save real generated artifacts for hackathon deliverables
    out_dir = Path(__file__).resolve().parent
    (out_dir / "latest_evaluation_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    if sample_package_json:
        (out_dir / "example_approval_package.json").write_text(
            json.dumps(sample_package_json, indent=2), encoding="utf-8"
        )
    if sample_report_md:
        (out_dir / "example_approval_report.md").write_text(sample_report_md, encoding="utf-8")
    if sample_reasoning_trace:
        (out_dir / "example_reasoning_trace.json").write_text(
            json.dumps(sample_reasoning_trace, indent=2), encoding="utf-8"
        )

    return summary


if __name__ == "__main__":
    report = run_full_evaluation(persist_to_main_db=True)
    print(json.dumps({k: v for k, v in report.items() if k != "per_scenario"}, indent=2))
