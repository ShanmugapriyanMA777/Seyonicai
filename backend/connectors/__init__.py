"""Read-only connector interfaces (unified alias to backend.integrations)."""

from backend.integrations.base import ReadOnlyConnector
from backend.integrations.observability import (
    DatabaseSelectOnlyConnector,
    TelemetryDBReadOnlyConnector,
    get_connector_registry,
    query_dependency_graph_readonly,
)

__all__ = [
    "ReadOnlyConnector",
    "DatabaseSelectOnlyConnector",
    "TelemetryDBReadOnlyConnector",
    "get_connector_registry",
    "query_dependency_graph_readonly",
]
