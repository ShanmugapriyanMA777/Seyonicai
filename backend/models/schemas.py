"""Validated Pydantic request and response models for SEYONEX AI."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class SignalCreateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=256)
    service_name: str = Field(..., min_length=2, max_length=128)
    metric_name: str = Field(default="error_rate_pct", min_length=1, max_length=128)
    observed_value: float = Field(...)
    baseline_mean: Optional[float] = Field(default=1.0)
    timestamp: Optional[str] = Field(default=None)
    source: str = Field(default="Manual Signal Entry", max_length=128)
    raw_message: str = Field(default="", max_length=8000)
    affected_services: Optional[List[str]] = Field(default=None)
    is_simulated: bool = Field(default=True)
    actor: str = Field(default="sre.lead", max_length=128)
    role: str = Field(default="SRE_APPROVER", max_length=64)

    @field_validator("service_name", "metric_name")
    @classmethod
    def _strip_non_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned


class IncidentCreateRequest(BaseModel):
    signal_id: Optional[str] = Field(default=None)
    title: str = Field(..., min_length=3, max_length=256)
    summary: str = Field(default="", max_length=8000)
    service_name: str = Field(..., min_length=2, max_length=128)
    metric_name: str = Field(default="error_rate_pct", max_length=128)
    observed_value: Optional[float] = Field(default=None)
    baseline_mean: Optional[float] = Field(default=1.0)
    signal_source: str = Field(default="API Incident Intake", max_length=128)
    timestamp: Optional[str] = Field(default=None)
    is_simulated: bool = Field(default=True)
    actor: str = Field(default="sre.lead", max_length=128)
    role: str = Field(default="SRE_APPROVER", max_length=64)


class InvestigateSignalRequest(BaseModel):
    scenario_key: Optional[str] = Field(
        default=None,
        description="Optional synthetic simulator scenario key to materialize and investigate",
    )
    signal_id: Optional[str] = Field(default=None)
    service_name: Optional[str] = Field(default=None, description="Target service name for custom signal")
    metric_name: Optional[str] = Field(default="error_rate_pct", description="Observed metric name")
    observed_value: Optional[float] = Field(default=None, description="Observed metric value")
    baseline_mean: Optional[float] = Field(default=None, description="Optional baseline mean hint")
    timestamp: Optional[str] = Field(default=None)
    source: Optional[str] = Field(default=None)
    title: Optional[str] = Field(default=None, description="Custom signal title")
    raw_message: Optional[str] = Field(default=None, max_length=8000, description="Custom signal message or log line")
    level: Literal["LEVEL_01", "LEVEL_02"] = Field(default="LEVEL_02")
    actor: str = Field(default="sre.lead")
    role: str = Field(default="SRE_APPROVER")


class InvestigateIncidentRequest(BaseModel):
    level: Literal["LEVEL_01", "LEVEL_02"] = Field(default="LEVEL_02")
    actor: str = Field(default="sre.lead", max_length=128)
    role: str = Field(default="SRE_APPROVER", max_length=64)


class ApprovalDecisionRequest(BaseModel):
    engineer_id: str = Field(..., min_length=2, max_length=128)
    decision: Literal["APPROVE", "REJECT", "REQUEST_MORE_INVESTIGATION"]
    comments: str = Field(default="", max_length=2000)
    role: str = Field(default="SRE_APPROVER")
