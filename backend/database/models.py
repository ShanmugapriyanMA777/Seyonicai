"""Normalized 19-table SQLAlchemy schema for SEYONEX AI."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(64), unique=True, nullable=False, index=True)
    permissions = Column(JSON, nullable=False, default=list)
    read_only_enforced = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(128), unique=True, nullable=False)
    full_name = Column(String(128), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    role = relationship("Role", back_populates="users")


class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), unique=True, nullable=False, index=True)
    source_type = Column(String(64), nullable=False)  # prometheus, opentelemetry, opensearch, gcp, simulator
    mode = Column(String(32), nullable=False, default="simulated")  # simulated | read_only_connector
    endpoint_masked = Column(String(256), nullable=True)
    is_read_only = Column(Boolean, nullable=False, default=True)
    status = Column(String(32), nullable=False, default="CONNECTED")
    retention_days = Column(Integer, nullable=False, default=90)
    config_json = Column(JSON, nullable=False, default=dict)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("is_read_only = 1", name="ck_data_sources_readonly"),
    )


class MonitoredService(Base):
    __tablename__ = "monitored_services"

    id = Column(Integer, primary_key=True, autoincrement=True)
    service_name = Column(String(128), unique=True, nullable=False, index=True)
    domain = Column(String(64), nullable=False, default="platform")
    tier = Column(String(32), nullable=False, default="tier-1")
    owner_team = Column(String(64), nullable=False, default="sre-core")
    data_source_id = Column(Integer, ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    health_status = Column(String(32), nullable=False, default="HEALTHY")
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class TelemetryEvent(Base):
    __tablename__ = "telemetry_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(64), unique=True, nullable=False, index=True)
    service_name = Column(String(128), nullable=False, index=True)
    data_source_id = Column(Integer, ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(32), nullable=False, index=True)  # metric | log | trace | config_change | deployment
    severity = Column(String(24), nullable=False, default="INFO")
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    is_simulated = Column(Boolean, nullable=False, default=True)
    payload_json = Column(JSON, nullable=False, default=dict)
    retention_expires_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_telemetry_service_ts", "service_name", "timestamp"),
    )


class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anomaly_id = Column(String(64), unique=True, nullable=False, index=True)
    service_name = Column(String(128), nullable=False, index=True)
    metric_name = Column(String(128), nullable=False)
    observed_value = Column(Float, nullable=False)
    baseline_mean = Column(Float, nullable=False)
    z_score = Column(Float, nullable=False)
    isolation_score = Column(Float, nullable=False)
    is_genuine_incident = Column(Boolean, nullable=False, default=True)
    severity = Column(String(24), nullable=False, default="MEDIUM")
    detected_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    details_json = Column(JSON, nullable=False, default=dict)


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(String(256), nullable=False)
    summary = Column(Text, nullable=False)
    signal_source = Column(String(128), nullable=False)
    affected_services = Column(JSON, nullable=False, default=list)
    failure_domain = Column(String(64), nullable=False, default="unknown")
    severity = Column(String(24), nullable=False, default="HIGH")
    status = Column(String(32), nullable=False, default="OPEN", index=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    detected_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    raw_signal_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    investigation_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    level = Column(String(16), nullable=False, default="LEVEL_02")  # LEVEL_01 | LEVEL_02
    status = Column(String(32), nullable=False, default="RUNNING", index=True)
    current_agent = Column(String(64), nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    latency_ms = Column(Float, nullable=True)
    token_usage_json = Column(JSON, nullable=False, default=dict)
    tool_calls_count = Column(Integer, nullable=False, default=0)
    state_checkpoint_json = Column(JSON, nullable=False, default=dict)
    reasoning_trace_json = Column(JSON, nullable=False, default=list)


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    execution_id = Column(String(64), unique=True, nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    agent_name = Column(String(64), nullable=False, index=True)
    step_order = Column(Integer, nullable=False)
    status = Column(String(32), nullable=False, default="COMPLETED")
    started_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Float, nullable=False, default=0.0)
    input_summary = Column(Text, nullable=True)
    output_summary = Column(Text, nullable=True)
    tokens_used = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    evidence_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    source_type = Column(String(32), nullable=False)  # log | metric | trace | config | deployment | history
    source_name = Column(String(128), nullable=False)
    timestamp = Column(String(64), nullable=False)
    retrieval_timestamp = Column(String(64), nullable=False)
    reference_id = Column(String(128), nullable=False)
    summary = Column(Text, nullable=False)
    relevance = Column(String(32), nullable=False, default="supporting")  # supporting | contradictory | neutral
    integrity_status = Column(String(32), nullable=False, default="verified")
    raw_observation_json = Column(JSON, nullable=False, default=dict)
    is_simulated = Column(Boolean, nullable=False, default=True)


class RootCauseHypothesis(Base):
    __tablename__ = "root_cause_hypotheses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    hypothesis_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(256), nullable=False)
    description = Column(Text, nullable=False)
    failure_domain = Column(String(64), nullable=False)
    supporting_evidence_ids = Column(JSON, nullable=False, default=list)
    contradictory_evidence_ids = Column(JSON, nullable=False, default=list)
    missing_evidence = Column(JSON, nullable=False, default=list)
    temporal_consistency = Column(Float, nullable=False, default=0.0)
    dependency_consistency = Column(Float, nullable=False, default=0.0)
    confidence_score = Column(Float, nullable=False, default=0.0)
    status = Column(String(32), nullable=False, default="candidate")  # selected | rejected | inconclusive | candidate
    rank = Column(Integer, nullable=False, default=1)


class DiagnosisReport(Base):
    __tablename__ = "diagnosis_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    report_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    probable_root_cause = Column(Text, nullable=False)
    causal_explanation = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="PROBABLE")  # CONFIRMED | PROBABLE | INCONCLUSIVE
    cited_evidence_ids = Column(JSON, nullable=False, default=list)
    alternative_explanations = Column(JSON, nullable=False, default=list)
    missing_information = Column(JSON, nullable=False, default=list)
    report_markdown = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ConfidenceAssessment(Base):
    __tablename__ = "confidence_assessments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    assessment_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    overall_score = Column(Float, nullable=False)
    classification = Column(String(32), nullable=False)  # HIGH | MODERATE | LOW | INCONCLUSIVE
    evidence_quality_score = Column(Float, nullable=False)
    source_reliability_score = Column(Float, nullable=False)
    temporal_consistency_score = Column(Float, nullable=False)
    metric_relationship_score = Column(Float, nullable=False)
    trace_relationship_score = Column(Float, nullable=False)
    dependency_consistency_score = Column(Float, nullable=False)
    historical_consistency_score = Column(Float, nullable=False)
    contradiction_penalty = Column(Float, nullable=False, default=0.0)
    uncertainty_notes = Column(JSON, nullable=False, default=list)
    formula_version = Column(String(32), nullable=False, default="confidence-v1.0")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class DependencyRelationship(Base):
    __tablename__ = "dependency_relationships"

    id = Column(Integer, primary_key=True, autoincrement=True)
    relationship_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), nullable=True, index=True)
    upstream_service = Column(String(128), nullable=False, index=True)
    downstream_service = Column(String(128), nullable=False, index=True)
    relationship_type = Column(String(64), nullable=False, default="calls")
    confidence_type = Column(String(32), nullable=False, default="CONFIRMED")  # CONFIRMED | INFERRED
    evidence_id = Column(String(64), nullable=True)
    latency_impact_ms = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ApprovalPackage(Base):
    __tablename__ = "approval_packages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    package_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    status = Column(String(48), nullable=False, default="PENDING_APPROVAL", index=True)
    package_json = Column(JSON, nullable=False)
    report_markdown = Column(Text, nullable=False)
    model_identifier = Column(String(128), nullable=False)
    model_version = Column(String(64), nullable=False)
    prompt_version = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ApprovalDecision(Base):
    __tablename__ = "approval_decisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    decision_id = Column(String(64), unique=True, nullable=False, index=True)
    package_id = Column(String(64), ForeignKey("approval_packages.package_id", ondelete="CASCADE"), nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    engineer_id = Column(String(128), nullable=False)
    decision = Column(String(48), nullable=False)  # APPROVE | REJECT | REQUEST_MORE_INVESTIGATION
    comments = Column(Text, nullable=False, default="")
    package_version = Column(Integer, nullable=False, default=1)
    executed_remediation = Column(Boolean, nullable=False, default=False)
    decided_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("executed_remediation = 0", name="ck_approval_never_executes"),
        CheckConstraint(
            "decision IN ('APPROVE', 'REJECT', 'REQUEST_MORE_INVESTIGATION')",
            name="ck_approval_decision_enum",
        ),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    audit_id = Column(String(64), unique=True, nullable=False, index=True)
    actor = Column(String(128), nullable=False)
    action_type = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(String(128), nullable=True)
    access_mode = Column(String(32), nullable=False, default="READ_ONLY")
    tool_name = Column(String(128), nullable=True)
    policy_check_passed = Column(Boolean, nullable=False, default=True)
    details_json = Column(JSON, nullable=False, default=dict)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class ModelRegistry(Base):
    __tablename__ = "model_registry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_id = Column(String(128), unique=True, nullable=False, index=True)
    provider = Column(String(64), nullable=False)
    model_name = Column(String(128), nullable=False)
    model_version = Column(String(64), nullable=False)
    prompt_version = Column(String(64), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    capabilities_json = Column(JSON, nullable=False, default=dict)
    registered_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), unique=True, nullable=False, index=True)
    dataset_name = Column(String(128), nullable=False)
    total_scenarios = Column(Integer, nullable=False)
    precision = Column(Float, nullable=False)
    recall = Column(Float, nullable=False)
    false_positive_rate = Column(Float, nullable=False)
    root_cause_accuracy = Column(Float, nullable=False)
    citation_correctness = Column(Float, nullable=False)
    unsupported_claim_rate = Column(Float, nullable=False)
    completeness_score = Column(Float, nullable=False)
    confidence_calibration_error = Column(Float, nullable=False)
    avg_latency_ms = Column(Float, nullable=False)
    total_tokens = Column(Integer, nullable=False)
    total_tool_calls = Column(Integer, nullable=False)
    security_violations = Column(Integer, nullable=False, default=0)
    results_json = Column(JSON, nullable=False, default=dict)
    executed_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
