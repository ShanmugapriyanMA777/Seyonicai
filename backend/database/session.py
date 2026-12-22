"""Database engine, session management, and initial reference data seeding."""

from contextlib import contextmanager
from datetime import datetime, timezone
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session

from backend.config import get_settings
from backend.database.models import (
    Base,
    DataSource,
    ModelRegistry,
    Role,
    User,
)

settings = get_settings()

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    """Create tables and seed default RBAC roles, users, model registry, and read-only data sources."""
    Base.metadata.create_all(bind=engine)
    with db_session() as db:
        if db.query(Role).count() == 0:
            roles = [
                Role(
                    name="SRE_APPROVER",
                    permissions=[
                        "read:telemetry",
                        "read:incidents",
                        "trigger:investigation",
                        "record:approval_decision",
                        "read:audit",
                    ],
                    read_only_enforced=True,
                ),
                Role(
                    name="INVESTIGATOR_VIEWER",
                    permissions=["read:telemetry", "read:incidents", "read:audit"],
                    read_only_enforced=True,
                ),
                Role(
                    name="SECURITY_AUDITOR",
                    permissions=["read:incidents", "read:audit", "read:security_policy"],
                    read_only_enforced=True,
                ),
            ]
            db.add_all(roles)
            db.flush()

            users = [
                User(
                    username="sre.lead",
                    email="sre.lead@seyonex.local",
                    full_name="Arjun Mehta (Principal SRE)",
                    role_id=roles[0].id,
                    is_active=True,
                ),
                User(
                    username="sec.auditor",
                    email="sec.auditor@seyonex.local",
                    full_name="Priya Nair (Security Architect)",
                    role_id=roles[2].id,
                    is_active=True,
                ),
            ]
            db.add_all(users)

        if db.query(DataSource).count() == 0:
            sources = [
                DataSource(
                    name="Synthetic Telemetry Simulator",
                    source_type="simulator",
                    mode="simulated",
                    endpoint_masked="internal://telemetry-simulator/v1",
                    is_read_only=True,
                    status="CONNECTED",
                    retention_days=settings.DATA_RETENTION_DAYS,
                    config_json={"label": "[SIMULATED]", "read_only": True},
                    last_synced_at=datetime.now(timezone.utc),
                ),
                DataSource(
                    name="Prometheus Metrics Connector",
                    source_type="prometheus",
                    mode="read_only_connector" if settings.PROMETHEUS_READONLY_URL else "simulated",
                    endpoint_masked=settings.PROMETHEUS_READONLY_URL or "simulated://prometheus-readonly:9090",
                    is_read_only=True,
                    status="CONNECTED" if settings.PROMETHEUS_READONLY_URL else "SIMULATED_FALLBACK",
                    retention_days=settings.DATA_RETENTION_DAYS,
                    config_json={"http_methods_allowed": ["GET"], "query_timeout_s": 5},
                    last_synced_at=datetime.now(timezone.utc),
                ),
                DataSource(
                    name="OpenSearch Log Connector",
                    source_type="opensearch",
                    mode="read_only_connector" if settings.OPENSEARCH_READONLY_URL else "simulated",
                    endpoint_masked=settings.OPENSEARCH_READONLY_URL or "simulated://opensearch-readonly:9200",
                    is_read_only=True,
                    status="CONNECTED" if settings.OPENSEARCH_READONLY_URL else "SIMULATED_FALLBACK",
                    retention_days=settings.DATA_RETENTION_DAYS,
                    config_json={"http_methods_allowed": ["GET"], "select_only": True},
                    last_synced_at=datetime.now(timezone.utc),
                ),
                DataSource(
                    name="OpenTelemetry Trace Connector",
                    source_type="opentelemetry",
                    mode="read_only_connector" if settings.OTEL_COLLECTOR_READONLY_URL else "simulated",
                    endpoint_masked=settings.OTEL_COLLECTOR_READONLY_URL or "simulated://otel-readonly:4317",
                    is_read_only=True,
                    status="CONNECTED" if settings.OTEL_COLLECTOR_READONLY_URL else "SIMULATED_FALLBACK",
                    retention_days=settings.DATA_RETENTION_DAYS,
                    config_json={"read_only": True},
                    last_synced_at=datetime.now(timezone.utc),
                ),
                DataSource(
                    name="GCP Cloud Observability (Read-Only)",
                    source_type="gcp",
                    mode="read_only_connector" if settings.GCP_PROJECT_ID else "simulated",
                    endpoint_masked=f"gcp://{settings.GCP_PROJECT_ID}" if settings.GCP_PROJECT_ID else "simulated://gcp-readonly-viewer",
                    is_read_only=True,
                    status="CONNECTED" if settings.GCP_PROJECT_ID else "SIMULATED_FALLBACK",
                    retention_days=settings.DATA_RETENTION_DAYS,
                    config_json={"iam_role": "roles/monitoring.viewer", "read_only": True},
                    last_synced_at=datetime.now(timezone.utc),
                ),
            ]
            db.add_all(sources)

        if db.query(ModelRegistry).count() == 0:
            db.add(
                ModelRegistry(
                    model_id=settings.MODEL_IDENTIFIER,
                    provider=settings.LLM_PROVIDER,
                    model_name=settings.MODEL_IDENTIFIER,
                    model_version=settings.MODEL_VERSION,
                    prompt_version=settings.PROMPT_VERSION,
                    is_active=True,
                    capabilities_json={
                        "evidence_grounded_reasoning": True,
                        "read_only_tools_only": True,
                        "prompt_injection_hardened": True,
                    },
                )
            )
