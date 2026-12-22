"""Base interface for strictly read-only observability connectors."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session


class ReadOnlyConnector(ABC):
    """Abstract base class for read-only telemetry and metadata connectors."""

    connector_name: str = "base_readonly"
    source_type: str = "generic"
    is_read_only: bool = True

    def __init__(self, endpoint_url: str = "", timeout_seconds: float = 5.0):
        self.endpoint_url = endpoint_url.strip()
        self.timeout_seconds = timeout_seconds

    @property
    def is_simulated(self) -> bool:
        return not bool(self.endpoint_url)

    @property
    def mode_label(self) -> str:
        return "REAL_READ_ONLY_CONNECTOR" if not self.is_simulated else "SIMULATED"

    @abstractmethod
    def query_records(
        self,
        db: Session,
        service_name: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Retrieve read-only records without mutating target systems."""
