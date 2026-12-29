"""Read-only Prometheus, OpenSearch, OpenTelemetry, GCP, and SELECT-only DB connectors."""

from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database.models import DependencyRelationship, TelemetryEvent
from backend.integrations.base import ReadOnlyConnector
from backend.security.guardrails import validate_http_method, validate_sql_select_only
from backend.security.sanitizer import sanitize_untrusted_payload


class TelemetryDBReadOnlyConnector(ReadOnlyConnector):
    """Reads ingested telemetry events (simulated or live-ingested) from SEYONEX storage."""

    def __init__(self, connector_name: str, source_type: str, endpoint_url: str = ""):
        super().__init__(endpoint_url=endpoint_url)
        self.connector_name = connector_name
        self.source_type = source_type

    def _query_local_events(
        self,
        db: Session,
        service_name: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        q = db.query(TelemetryEvent)
        if service_name:
            q = q.filter(TelemetryEvent.service_name == service_name)
        if event_type:
            q = q.filter(TelemetryEvent.event_type == event_type)
        rows = q.order_by(TelemetryEvent.timestamp.desc()).limit(limit).all()
        results: List[Dict[str, Any]] = []
        for row in rows:
            sanitized_payload, injections = sanitize_untrusted_payload(row.payload_json or {})
            results.append({
                "event_id": row.event_id,
                "service_name": row.service_name,
                "event_type": row.event_type,
                "severity": row.severity,
                "timestamp": row.timestamp.isoformat() if row.timestamp else "",
                "is_simulated": row.is_simulated,
                "data_origin_label": "[SIMULATED]" if row.is_simulated else "[REAL_CONNECTOR]",
                "payload": sanitized_payload,
                "prompt_injections_neutralized": injections,
            })
        return results

    def query_records(
        self,
        db: Session,
        service_name: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        if self.endpoint_url:
            method = validate_http_method("GET")
            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.request(
                        method,
                        f"{self.endpoint_url.rstrip('/')}/health",
                        params={"service": service_name or ""},
                    )
                    if resp.status_code == 200:
                        sanitized, injections = sanitize_untrusted_payload(resp.json())
                        return [{
                            "event_id": f"EXT-{self.source_type.upper()}",
                            "service_name": service_name or "external",
                            "event_type": event_type or self.source_type,
                            "severity": "INFO",
                            "is_simulated": False,
                            "data_origin_label": "[REAL_CONNECTOR]",
                            "payload": sanitized,
                            "prompt_injections_neutralized": injections,
                        }]
            except Exception:
                pass
        return self._query_local_events(db, service_name=service_name, event_type=event_type, limit=limit)


class DatabaseSelectOnlyConnector(ReadOnlyConnector):
    """Executes strictly validated SELECT/WITH SQL queries for metadata/evidence inspection."""

    connector_name = "database_select_only"
    source_type = "sql_readonly"

    def query_records(
        self,
        db: Session,
        service_name: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        return self.execute_select(
            db,
            "SELECT service_name, domain, component_type, tier, health_status, is_simulated FROM monitored_services LIMIT :lim",
            {"lim": limit},
        )

    def execute_select(self, db: Session, sql: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        safe_sql = validate_sql_select_only(sql)
        result = db.execute(text(safe_sql), params or {})
        columns = list(result.keys())
        rows = []
        for r in result.fetchall():
            row_dict = dict(zip(columns, r))
            sanitized, _ = sanitize_untrusted_payload(row_dict)
            rows.append(sanitized)
        return rows


def get_connector_registry() -> Dict[str, ReadOnlyConnector]:
    settings = get_settings()
    return {
        "prometheus": TelemetryDBReadOnlyConnector(
            "Prometheus Read-Only Connector", "prometheus", settings.PROMETHEUS_READONLY_URL
        ),
        "opensearch": TelemetryDBReadOnlyConnector(
            "OpenSearch Read-Only Connector", "opensearch", settings.OPENSEARCH_READONLY_URL
        ),
        "opentelemetry": TelemetryDBReadOnlyConnector(
            "OpenTelemetry Read-Only Connector", "opentelemetry", settings.OTEL_COLLECTOR_READONLY_URL
        ),
        "gcp": TelemetryDBReadOnlyConnector(
            "GCP Observability Read-Only Connector", "gcp", settings.GCP_PROJECT_ID
        ),
        "sql_readonly": DatabaseSelectOnlyConnector(),
    }


def query_dependency_graph_readonly(db: Session, service_name: Optional[str] = None) -> List[Dict[str, Any]]:
    q = db.query(DependencyRelationship)
    if service_name:
        all_rows = db.query(DependencyRelationship).all()
        # Directional upstream ancestors (who feeds into service_name)
        up_set = {service_name}
        for _ in range(4):
            added = False
            for r in all_rows:
                if r.downstream_service in up_set and r.upstream_service not in up_set:
                    up_set.add(r.upstream_service)
                    added = True
            if not added:
                break
        # Directional downstream descendants (what service_name feeds/impacts)
        down_set = {service_name}
        for _ in range(4):
            added = False
            for r in all_rows:
                if r.upstream_service in down_set and r.downstream_service not in down_set:
                    down_set.add(r.downstream_service)
                    added = True
            if not added:
                break
        rows = [
            r
            for r in all_rows
            if (r.upstream_service in up_set and r.downstream_service in up_set)
            or (r.upstream_service in down_set and r.downstream_service in down_set)
        ]
    else:
        rows = q.all()

    return [
        {
            "relationship_id": r.relationship_id,
            "incident_id": r.incident_id,
            "upstream_service": r.upstream_service,
            "downstream_service": r.downstream_service,
            "relationship_type": r.relationship_type,
            "upstream_type": r.upstream_type,
            "downstream_type": r.downstream_type,
            "confidence_type": r.confidence_type,
            "evidence_id": r.evidence_id,
            "latency_impact_ms": r.latency_impact_ms,
        }
        for r in rows
    ]
