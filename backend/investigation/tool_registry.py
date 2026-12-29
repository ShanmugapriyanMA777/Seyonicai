"""Reusable investigation tool registry with schemas, read-only enforcement, timeouts, DB persistence, and audits."""

import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database.models import Incident, ToolCallRecord
from backend.integrations.observability import (
    DatabaseSelectOnlyConnector,
    get_connector_registry,
    query_dependency_graph_readonly,
)
from backend.intelligence.observability_telemetry import SECURITY_BLOCKS_TOTAL, TOOL_CALLS_TOTAL
from backend.security.audit import record_audit_event
from backend.security.guardrails import ALLOWED_ACCESS_LEVEL, validate_tool_read_only
from backend.security.sanitizer import sanitize_untrusted_payload


class ServiceQueryInput(BaseModel):
    service_name: Optional[str] = Field(default=None, description="Target service name filter")
    limit: int = Field(default=30, ge=1, le=200, description="Max records to retrieve")


class HistorySearchInput(BaseModel):
    failure_domain: Optional[str] = Field(default=None, description="Optional failure domain filter")
    exclude_incident_id: Optional[str] = Field(default=None, description="Current incident ID to exclude")
    limit: int = Field(default=10, ge=1, le=50)


class SelectSqlInput(BaseModel):
    sql: str = Field(..., description="Strictly SELECT or WITH read-only SQL query")


class ToolOutputEnvelope(BaseModel):
    tool_name: str
    access_level: str = ALLOWED_ACCESS_LEVEL
    status: str
    duration_ms: float
    record_count: int
    records: List[Dict[str, Any]]
    prompt_injections_neutralized: List[str] = Field(default_factory=list)
    data_availability: str = "AVAILABLE"


@dataclass
class InvestigationToolSpec:
    name: str
    purpose: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    access_level: str
    timeout_seconds: float
    audit_required: bool
    handler: Callable[[Session, Dict[str, Any]], List[Dict[str, Any]]]

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "purpose": self.purpose,
            "input_schema": self.input_model.model_json_schema(),
            "output_schema": self.output_model.model_json_schema(),
            "access_level": self.access_level,
            "timeout_seconds": self.timeout_seconds,
            "audit_required": self.audit_required,
        }


class InvestigationToolRegistry:
    """Central allowlisted read-only tool registry for autonomous agent investigations."""

    def __init__(self) -> None:
        self._tools: Dict[str, InvestigationToolSpec] = {}
        self._register_builtin_tools()

    def register(self, spec: InvestigationToolSpec) -> None:
        validate_tool_read_only(spec.name, spec.access_level)
        self._tools[spec.name] = spec

    def list_tools(self) -> List[Dict[str, Any]]:
        return [spec.describe() for spec in self._tools.values()]

    def execute_tool(
        self,
        db: Session,
        tool_name: str,
        args: Dict[str, Any],
        actor: str = "agent:evidence_investigator",
        incident_id: Optional[str] = None,
        investigation_id: Optional[str] = None,
    ) -> ToolOutputEnvelope:
        if tool_name not in self._tools:
            SECURITY_BLOCKS_TOTAL.labels(policy_type="unregistered_tool").inc()
            record_audit_event(
                db,
                actor=actor,
                action_type="TOOL_EXECUTION_BLOCKED",
                resource_type="investigation_tool",
                resource_id=incident_id,
                tool_name=tool_name,
                policy_check_passed=False,
                details={"reason": "Tool not registered in read-only allowlist", "args": args},
            )
            raise PermissionError(f"Tool '{tool_name}' is not allowlisted.")

        spec = self._tools[tool_name]
        validate_tool_read_only(spec.name, spec.access_level, args)
        validated_input = spec.input_model(**args).model_dump()

        start = time.perf_counter()
        injections: List[str] = []
        status = "SUCCESS"
        records: List[Dict[str, Any]] = []

        try:
            raw_records = spec.handler(db, validated_input)
            elapsed_s = time.perf_counter() - start
            if elapsed_s > spec.timeout_seconds:
                status = "TIMEOUT"
                records = []
            else:
                sanitized_records, injections = sanitize_untrusted_payload(raw_records)
                records = sanitized_records if isinstance(sanitized_records, list) else []
        except Exception as exc:
            status = f"ERROR: {exc}"
            records = []

        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
        availability = "AVAILABLE" if records else ("UNAVAILABLE_OR_EMPTY" if status == "SUCCESS" else status)

        TOOL_CALLS_TOTAL.labels(tool_name=tool_name, status=status.split(":")[0]).inc()

        # Persist tool_calls audit record when investigation_id/incident_id context exists
        if investigation_id or incident_id:
            db.add(
                ToolCallRecord(
                    tool_call_id=f"TC-{uuid.uuid4().hex[:12].upper()}",
                    investigation_id=investigation_id,
                    incident_id=incident_id,
                    agent_name=actor,
                    tool_name=tool_name,
                    access_level=spec.access_level,
                    arguments_json=validated_input,
                    status=status,
                    record_count=len(records),
                    duration_ms=duration_ms,
                    injections_neutralized=injections,
                    called_at=datetime.now(timezone.utc),
                )
            )
            db.flush()

        if spec.audit_required:
            record_audit_event(
                db,
                actor=actor,
                action_type="READ_ONLY_TOOL_CALL",
                resource_type="telemetry_evidence",
                resource_id=incident_id,
                tool_name=tool_name,
                policy_check_passed=True,
                details={
                    "access_level": spec.access_level,
                    "record_count": len(records),
                    "duration_ms": duration_ms,
                    "status": status,
                    "prompt_injections_neutralized": injections,
                },
            )

        return ToolOutputEnvelope(
            tool_name=tool_name,
            access_level=spec.access_level,
            status=status,
            duration_ms=duration_ms,
            record_count=len(records),
            records=records,
            prompt_injections_neutralized=injections,
            data_availability=availability,
        )

    def _register_builtin_tools(self) -> None:
        connectors = get_connector_registry()

        self.register(
            InvestigationToolSpec(
                name="query_logs_readonly",
                purpose="Retrieve read-only structured logs for a service within investigation window.",
                input_model=ServiceQueryInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=lambda db, a: connectors["opensearch"].query_records(
                    db, service_name=a.get("service_name"), event_type="log", limit=a.get("limit", 30)
                ),
            )
        )
        self.register(
            InvestigationToolSpec(
                name="query_metrics_readonly",
                purpose="Retrieve read-only time-series metrics for anomaly and threshold inspection.",
                input_model=ServiceQueryInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=lambda db, a: connectors["prometheus"].query_records(
                    db, service_name=a.get("service_name"), event_type="metric", limit=a.get("limit", 30)
                ),
            )
        )
        self.register(
            InvestigationToolSpec(
                name="query_traces_readonly",
                purpose="Retrieve distributed span/trace latency and error propagation records.",
                input_model=ServiceQueryInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=lambda db, a: connectors["opentelemetry"].query_records(
                    db, service_name=a.get("service_name"), event_type="trace", limit=a.get("limit", 30)
                ),
            )
        )
        self.register(
            InvestigationToolSpec(
                name="inspect_config_readonly",
                purpose="Inspect read-only configuration change events preceding an incident.",
                input_model=ServiceQueryInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=lambda db, a: connectors["gcp"].query_records(
                    db, service_name=a.get("service_name"), event_type="config_change", limit=a.get("limit", 20)
                ),
            )
        )
        self.register(
            InvestigationToolSpec(
                name="inspect_deployments_readonly",
                purpose="Inspect read-only deployment and release rollout metadata.",
                input_model=ServiceQueryInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=lambda db, a: connectors["gcp"].query_records(
                    db, service_name=a.get("service_name"), event_type="deployment", limit=a.get("limit", 20)
                ),
            )
        )
        self.register(
            InvestigationToolSpec(
                name="inspect_schema_metadata_readonly",
                purpose="Inspect read-only data contract, schema evolution diffs, and downstream field references.",
                input_model=ServiceQueryInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=lambda db, a: connectors["gcp"].query_records(
                    db, service_name=a.get("service_name"), event_type="schema_metadata", limit=a.get("limit", 20)
                ),
            )
        )
        self.register(
            InvestigationToolSpec(
                name="inspect_service_dependencies_readonly",
                purpose="Retrieve upstream/downstream service dependency edges and latency impacts.",
                input_model=ServiceQueryInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=lambda db, a: query_dependency_graph_readonly(db, service_name=a.get("service_name")),
            )
        )
        self.register(
            InvestigationToolSpec(
                name="search_historical_incidents_readonly",
                purpose="Retrieve historical resolved or past incidents for pattern comparison.",
                input_model=HistorySearchInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=self._search_history,
            )
        )
        self.register(
            InvestigationToolSpec(
                name="execute_select_query_readonly",
                purpose="Execute validated SELECT-only SQL inspection query against metadata store.",
                input_model=SelectSqlInput,
                output_model=ToolOutputEnvelope,
                access_level=ALLOWED_ACCESS_LEVEL,
                timeout_seconds=5.0,
                audit_required=True,
                handler=lambda db, a: DatabaseSelectOnlyConnector().execute_select(db, a["sql"]),
            )
        )

    @staticmethod
    def _search_history(db: Session, args: Dict[str, Any]) -> List[Dict[str, Any]]:
        q = db.query(Incident)
        if args.get("failure_domain"):
            q = q.filter(Incident.failure_domain == args["failure_domain"])
        if args.get("exclude_incident_id"):
            q = q.filter(Incident.incident_id != args["exclude_incident_id"])
        rows = q.order_by(Incident.detected_at.desc()).limit(args.get("limit", 10)).all()
        return [
            {
                "incident_id": r.incident_id,
                "title": r.title,
                "summary": r.summary,
                "failure_domain": r.failure_domain,
                "severity": r.severity,
                "affected_services": r.affected_services,
                "detected_at": r.detected_at.isoformat() if r.detected_at else "",
                "is_simulated": r.is_simulated,
            }
            for r in rows
        ]


tool_registry = InvestigationToolRegistry()
