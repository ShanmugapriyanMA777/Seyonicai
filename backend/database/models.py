"""Normalized PostgreSQL-first SQLAlchemy schema with UUID PKs, JSONB metadata, and read-only constraints.

Tables cover all SEYONEX AI Level 1 & Level 2 entities:
users, roles, data_sources, monitored_services, signals, telemetry_events, anomalies,
incidents, investigations, agent_runs, tool_calls, evidence, hypotheses,
incident_timeline, dependencies, diagnoses, confidence_assessments,
recommendations, risk_assessments, impact_assessments, validation_plans,
rollback_plans, approval_packages, approval_decisions, audit_logs,
scenario_fixtures, model_registry, evaluation_runs.
"""

import uuid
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
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

# Native JSONB on PostgreSQL with transparent JSON fallback for SQLite unit tests
JSONBType = JSONB().with_variant(JSON(), "sqlite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(64), unique=True, nullable=False, index=True)
    permissions = Column(JSONBType, nullable=False, default=list)
    read_only_enforced = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(128), unique=True, nullable=False)
    full_name = Column(String(128), nullable=False)
    role_id = Column(Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    role = relationship("Role", back_populates="users")


class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(128), unique=True, nullable=False, index=True)
    source_type = Column(String(64), nullable=False)  # prometheus, opentelemetry, opensearch, gcp, simulator
    mode = Column(String(32), nullable=False, default="simulated")  # simulated | read_only_connector
    endpoint_masked = Column(String(256), nullable=True)
    is_read_only = Column(Boolean, nullable=False, default=True)
    status = Column(String(32), nullable=False, default="CONNECTED")
    retention_days = Column(Integer, nullable=False, default=90)
    config_json = Column(JSONBType, nullable=False, default=dict)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        CheckConstraint("is_read_only = true", name="ck_data_sources_readonly"),
    )


class MonitoredService(Base):
    __tablename__ = "monitored_services"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    service_name = Column(String(128), unique=True, nullable=False, index=True)
    domain = Column(String(64), nullable=False, default="platform")
    component_type = Column(String(64), nullable=False, default="service")  # source_db | etl_job | warehouse | api | dashboard | service
    tier = Column(String(32), nullable=False, default="tier-1")
    owner_team = Column(String(64), nullable=False, default="sre-core")
    data_source_id = Column(Uuid(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    health_status = Column(String(32), nullable=False, default="HEALTHY")
    metadata_json = Column(JSONBType, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class Signal(Base):
    __tablename__ = "signals"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    signal_id = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(String(256), nullable=False)
    source = Column(String(128), nullable=False)
    service_name = Column(String(128), nullable=False, index=True)
    metric_name = Column(String(128), nullable=False)
    observed_value = Column(Float, nullable=True)
    baseline_mean = Column(Float, nullable=True)
    signal_timestamp = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    raw_message = Column(Text, nullable=False, default="")
    normalized_payload = Column(JSONBType, nullable=False, default=dict)
    is_simulated = Column(Boolean, nullable=False, default=True)
    retention_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class TelemetryEvent(Base):
    __tablename__ = "telemetry_events"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(String(64), unique=True, nullable=False, index=True)
    service_name = Column(String(128), nullable=False, index=True)
    data_source_id = Column(Uuid(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(32), nullable=False, index=True)  # metric | log | trace | config_change | deployment | schema_metadata
    severity = Column(String(24), nullable=False, default="INFO")
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    ingested_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    is_simulated = Column(Boolean, nullable=False, default=True)
    payload_json = Column(JSONBType, nullable=False, default=dict)
    retention_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        Index("ix_telemetry_service_ts", "service_name", "timestamp"),
    )


class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    details_json = Column(JSONBType, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(String(64), unique=True, nullable=False, index=True)
    signal_ref_id = Column(String(64), ForeignKey("signals.signal_id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(256), nullable=False)
    summary = Column(Text, nullable=False)
    signal_source = Column(String(128), nullable=False)
    affected_services = Column(JSONBType, nullable=False, default=list)
    failure_domain = Column(String(64), nullable=False, default="unknown", index=True)
    severity = Column(String(24), nullable=False, default="HIGH", index=True)
    status = Column(String(32), nullable=False, default="OPEN", index=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    detected_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    raw_signal_json = Column(JSONBType, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    token_usage_json = Column(JSONBType, nullable=False, default=dict)
    tool_calls_count = Column(Integer, nullable=False, default=0)
    state_checkpoint_json = Column(JSONBType, nullable=False, default=dict)
    reasoning_trace_json = Column(JSONBType, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class AgentExecution(Base):
    __tablename__ = "agent_runs"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    execution_id = Column(String(64), unique=True, nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=True, index=True)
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
    metadata_json = Column(JSONBType, nullable=False, default=dict)


class ToolCallRecord(Base):
    __tablename__ = "tool_calls"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tool_call_id = Column(String(64), unique=True, nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=True, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=True, index=True)
    agent_name = Column(String(64), nullable=False)
    tool_name = Column(String(128), nullable=False, index=True)
    access_level = Column(String(32), nullable=False, default="READ_ONLY")
    arguments_json = Column(JSONBType, nullable=False, default=dict)
    status = Column(String(64), nullable=False, default="SUCCESS")
    record_count = Column(Integer, nullable=False, default=0)
    duration_ms = Column(Float, nullable=False, default=0.0)
    injections_neutralized = Column(JSONBType, nullable=False, default=list)
    called_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    __table_args__ = (
        CheckConstraint("access_level = 'READ_ONLY'", name="ck_tool_calls_readonly"),
    )


class EvidenceRecord(Base):
    __tablename__ = "evidence"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_id = Column(String(64), unique=True, nullable=False, index=True)
    short_id = Column(String(16), nullable=False, default="EV-001", index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    source_type = Column(String(32), nullable=False, index=True)  # log | metric | trace | config | deployment | schema | history
    source_name = Column(String(128), nullable=False)
    timestamp = Column(String(64), nullable=False)
    retrieval_timestamp = Column(String(64), nullable=False)
    collection_method = Column(String(128), nullable=False, default="read_only_tool")
    reference_id = Column(String(128), nullable=False)
    content_hash = Column(String(128), nullable=False, default="")
    trust_classification = Column(String(64), nullable=False, default="UNTRUSTED_SIMULATED_TELEMETRY")
    summary = Column(Text, nullable=False)
    retrieved_content = Column(Text, nullable=False, default="")
    relevance = Column(String(32), nullable=False, default="supporting")  # supporting | contradictory | neutral
    integrity_status = Column(String(32), nullable=False, default="verified")
    raw_observation_json = Column(JSONBType, nullable=False, default=dict)
    embedding_json = Column(JSONBType, nullable=False, default=list)
    is_simulated = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class RootCauseHypothesis(Base):
    __tablename__ = "hypotheses"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hypothesis_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(256), nullable=False)
    description = Column(Text, nullable=False)
    failure_domain = Column(String(64), nullable=False)
    supporting_evidence_ids = Column(JSONBType, nullable=False, default=list)
    contradictory_evidence_ids = Column(JSONBType, nullable=False, default=list)
    supporting_requirements = Column(JSONBType, nullable=False, default=list)
    contradicting_requirements = Column(JSONBType, nullable=False, default=list)
    missing_evidence = Column(JSONBType, nullable=False, default=list)
    temporal_consistency = Column(Float, nullable=False, default=0.0)
    dependency_consistency = Column(Float, nullable=False, default=0.0)
    confidence_score = Column(Float, nullable=False, default=0.0)
    evidence_status = Column(String(32), nullable=False, default="INSUFFICIENT_EVIDENCE")  # SUPPORTED | CONTRADICTED | INSUFFICIENT_EVIDENCE | INCONCLUSIVE
    status = Column(String(32), nullable=False, default="candidate")  # selected | rejected | inconclusive | candidate
    rank = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class IncidentTimelineEvent(Base):
    __tablename__ = "incident_timeline"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timeline_event_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(String(64), nullable=False, index=True)
    category = Column(String(48), nullable=False)
    evidence_id = Column(String(64), nullable=False)
    reference_id = Column(String(128), nullable=False)
    service_name = Column(String(128), nullable=False)
    summary = Column(Text, nullable=False)
    causation_status = Column(String(48), nullable=False)
    relationship_note = Column(Text, nullable=False, default="")
    confidence_note = Column(Text, nullable=False, default="")
    metadata_json = Column(JSONBType, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class DependencyRelationship(Base):
    __tablename__ = "dependencies"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    relationship_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), nullable=True, index=True)
    upstream_service = Column(String(128), nullable=False, index=True)
    downstream_service = Column(String(128), nullable=False, index=True)
    relationship_type = Column(String(64), nullable=False, default="calls")
    upstream_type = Column(String(48), nullable=False, default="service")
    downstream_type = Column(String(48), nullable=False, default="service")
    confidence_type = Column(String(32), nullable=False, default="CONFIRMED")  # CONFIRMED | INFERRED
    evidence_id = Column(String(64), nullable=True)
    latency_impact_ms = Column(Float, nullable=True)
    metadata_json = Column(JSONBType, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class DiagnosisReport(Base):
    __tablename__ = "diagnoses"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    probable_root_cause = Column(Text, nullable=False)
    causal_chain = Column(JSONBType, nullable=False, default=list)
    causal_explanation = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="PROBABLE")  # CONFIRMED | PROBABLE | INCONCLUSIVE | FALSE_ALARM
    cited_evidence_ids = Column(JSONBType, nullable=False, default=list)
    contradictory_evidence_ids = Column(JSONBType, nullable=False, default=list)
    alternative_explanations = Column(JSONBType, nullable=False, default=list)
    missing_information = Column(JSONBType, nullable=False, default=list)
    report_markdown = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class ConfidenceAssessment(Base):
    __tablename__ = "confidence_assessments"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    uncertainty_notes = Column(JSONBType, nullable=False, default=list)
    formula_version = Column(String(32), nullable=False, default="confidence-calibrated-v2.0")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class RemediationRecommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recommendation_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    recommended_action = Column(Text, nullable=False)
    technical_explanation = Column(Text, nullable=False)
    affected_components = Column(JSONBType, nullable=False, default=list)
    preconditions = Column(JSONBType, nullable=False, default=list)
    options_json = Column(JSONBType, nullable=False, default=list)
    missing_information = Column(JSONBType, nullable=False, default=list)
    execution_permitted = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("execution_permitted = false", name="ck_recommendations_no_execution"),
    )


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    risk_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    recommendation_id = Column(String(64), ForeignKey("recommendations.recommendation_id", ondelete="CASCADE"), nullable=True)
    risk_severity = Column(String(32), nullable=False, default="MEDIUM")
    potential_risks = Column(JSONBType, nullable=False, default=list)
    mitigation_notes = Column(JSONBType, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ImpactAssessment(Base):
    __tablename__ = "impact_assessments"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    impact_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    recommendation_id = Column(String(64), ForeignKey("recommendations.recommendation_id", ondelete="CASCADE"), nullable=True)
    expected_impact = Column(Text, nullable=False)
    business_impact = Column(Text, nullable=False)
    technical_impact = Column(Text, nullable=False, default="")
    affected_components = Column(JSONBType, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ValidationPlan(Base):
    __tablename__ = "validation_plans"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    validation_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    recommendation_id = Column(String(64), ForeignKey("recommendations.recommendation_id", ondelete="CASCADE"), nullable=True)
    validation_steps = Column(JSONBType, nullable=False, default=list)
    success_criteria = Column(JSONBType, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class RollbackPlan(Base):
    __tablename__ = "rollback_plans"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rollback_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    recommendation_id = Column(String(64), ForeignKey("recommendations.recommendation_id", ondelete="CASCADE"), nullable=True)
    rollback_steps = Column(JSONBType, nullable=False, default=list)
    rollback_triggers = Column(JSONBType, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ApprovalPackage(Base):
    __tablename__ = "approval_packages"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    package_id = Column(String(64), unique=True, nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    investigation_id = Column(String(64), ForeignKey("investigations.investigation_id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    status = Column(String(48), nullable=False, default="PENDING_HUMAN_APPROVAL", index=True)
    execution_permitted = Column(Boolean, nullable=False, default=False)
    package_json = Column(JSONBType, nullable=False)
    report_markdown = Column(Text, nullable=False)
    model_identifier = Column(String(128), nullable=False)
    model_version = Column(String(64), nullable=False)
    prompt_version = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        CheckConstraint("execution_permitted = false", name="ck_approval_package_never_executes"),
    )


class ApprovalDecision(Base):
    __tablename__ = "approval_decisions"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    decision_id = Column(String(64), unique=True, nullable=False, index=True)
    package_id = Column(String(64), ForeignKey("approval_packages.package_id", ondelete="CASCADE"), nullable=False, index=True)
    incident_id = Column(String(64), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True)
    engineer_id = Column(String(128), nullable=False)
    reviewer_role = Column(String(64), nullable=False, default="SRE_APPROVER")
    decision = Column(String(48), nullable=False)  # APPROVE | REJECT | REQUEST_MORE_INVESTIGATION
    comments = Column(Text, nullable=False, default="")
    package_version = Column(Integer, nullable=False, default=1)
    executed_remediation = Column(Boolean, nullable=False, default=False)
    decided_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("executed_remediation = false", name="ck_approval_never_executes"),
        CheckConstraint(
            "decision IN ('APPROVE', 'REJECT', 'REQUEST_MORE_INVESTIGATION')",
            name="ck_approval_decision_enum",
        ),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    audit_id = Column(String(64), unique=True, nullable=False, index=True)
    actor = Column(String(128), nullable=False)
    action_type = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(String(128), nullable=True, index=True)
    access_mode = Column(String(32), nullable=False, default="READ_ONLY")
    tool_name = Column(String(128), nullable=True)
    policy_check_passed = Column(Boolean, nullable=False, default=True)
    details_json = Column(JSONBType, nullable=False, default=dict)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class ScenarioFixture(Base):
    __tablename__ = "scenario_fixtures"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scenario_key = Column(String(96), unique=True, nullable=False, index=True)
    title = Column(String(256), nullable=False)
    category = Column(String(64), nullable=False, default="standard")
    failure_domain = Column(String(64), nullable=False)
    severity = Column(String(24), nullable=False)
    is_unseen_eval = Column(Boolean, nullable=False, default=False)
    is_simulated = Column(Boolean, nullable=False, default=True)
    fixture_json = Column(JSONBType, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class ModelRegistry(Base):
    __tablename__ = "model_registry"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(String(128), unique=True, nullable=False, index=True)
    provider = Column(String(64), nullable=False)
    model_name = Column(String(128), nullable=False)
    model_version = Column(String(64), nullable=False)
    prompt_version = Column(String(64), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    capabilities_json = Column(JSONBType, nullable=False, default=dict)
    registered_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    results_json = Column(JSONBType, nullable=False, default=dict)
    executed_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
