"""Agent 01: Signal Observer — parse, normalize, extract metadata, and quarantine untrusted signal fields."""

from datetime import datetime, timezone
import time
from typing import Any, Dict
from sqlalchemy.orm import Session

from backend.agents.common import record_step
from backend.orchestration.state import InvestigationState
from backend.security.sanitizer import sanitize_untrusted_payload, wrap_untrusted_observation


def agent_01_signal_observer(state: InvestigationState, _db: Session) -> Dict[str, Any]:
    """Normalize incoming abnormal signal and quarantine untrusted text against prompt injection."""
    t0 = time.perf_counter()
    raw = dict(state.get("raw_signal") or {})
    sanitized_raw, injections = sanitize_untrusted_payload(raw)

    service_name = str(sanitized_raw.get("service_name") or "unknown-service").strip()
    metric_name = str(sanitized_raw.get("metric_name") or "error_rate_pct").strip()
    observed_val = sanitized_raw.get("observed_value")
    timestamp = str(sanitized_raw.get("timestamp") or datetime.now(timezone.utc).isoformat())
    title = str(sanitized_raw.get("title") or f"Abnormal signal on {service_name} ({metric_name})")

    normalized = {
        "signal_id": sanitized_raw.get("signal_id", "SIG-INBOUND"),
        "title": title,
        "service_name": service_name,
        "metric_name": metric_name,
        "observed_value": float(observed_val) if observed_val is not None else None,
        "baseline_mean_hint": sanitized_raw.get("baseline_mean"),
        "timestamp": timestamp,
        "source": sanitized_raw.get("source", "external_signal"),
        "affected_services": sanitized_raw.get("affected_services") or [service_name],
        "signal_characteristics": {
            "has_numeric_metric": observed_val is not None,
            "has_raw_message": bool(sanitized_raw.get("raw_message")),
            "source_origin": "SIMULATED" if raw.get("is_simulated", True) else "EXTERNAL_READ_ONLY",
        },
        "raw_message_quarantined": wrap_untrusted_observation(
            service_name, str(sanitized_raw.get("raw_message", ""))
        ),
        "raw_message_sanitized": str(sanitized_raw.get("raw_message", "")),
        "prompt_injections_neutralized": injections,
    }

    updates = record_step(
        state,
        agent_name="Agent 01: Signal Observer",
        step_order=1,
        started=t0,
        input_summary=f"Raw signal from {normalized['source']} for {service_name}",
        output_summary=(
            f"Normalized signal ({metric_name}={normalized['observed_value']}); "
            f"injections neutralized={len(injections)}"
        ),
        reasoning_note=(
            f"Normalized inbound signal for component '{service_name}', extracted timestamp {timestamp}, "
            f"and quarantined untrusted text ({len(injections)} injection pattern(s) neutralized)."
        ),
        tokens_used=85,
    )
    updates["normalized_signal"] = normalized
    updates["is_simulated"] = bool(raw.get("is_simulated", True))
    return updates
