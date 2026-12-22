"""Validated Pydantic request and response models."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class InvestigateSignalRequest(BaseModel):
    scenario_key: Optional[str] = Field(
        default=None,
        description="Optional synthetic simulator scenario key to materialize and investigate",
    )
    service_name: Optional[str] = Field(default=None, description="Target service name for custom signal")
    metric_name: Optional[str] = Field(default="error_rate_pct", description="Observed metric name")
    observed_value: Optional[float] = Field(default=None, description="Observed metric value")
    baseline_mean: Optional[float] = Field(default=None, description="Optional baseline mean hint")
    title: Optional[str] = Field(default=None, description="Custom signal title")
    raw_message: Optional[str] = Field(default=None, description="Custom signal message or log line")
    level: Literal["LEVEL_01", "LEVEL_02"] = Field(default="LEVEL_02")
    actor: str = Field(default="sre.lead")
    role: str = Field(default="SRE_APPROVER")


class ApprovalDecisionRequest(BaseModel):
    engineer_id: str = Field(..., min_length=2, max_length=128)
    decision: Literal["APPROVE", "REJECT", "REQUEST_MORE_INVESTIGATION"]
    comments: str = Field(default="", max_length=2000)
    role: str = Field(default="SRE_APPROVER")
