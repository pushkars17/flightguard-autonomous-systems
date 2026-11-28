from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class TelemetryAuditRequest(BaseModel):
    aircraft_id: str = Field(..., min_length=1, max_length=64, examples=["FG-A320-01"])
    operating_hours: float = Field(..., ge=0.0, le=100000.0, examples=[2450.0])
    vibration_level: float = Field(..., ge=0.0, le=50.0, examples=[1.85])
    egt_celsius: float = Field(..., ge=-100.0, le=2000.0, examples=[685.0])
    ambient_temp_c: float = Field(..., ge=-80.0, le=90.0, examples=[31.0])


class XAIDriverItem(BaseModel):
    feature: str
    label: str
    value: float
    attribution_score: float
    contribution_pct: float
    direction: str
    risk_probability: float


class TelemetryAuditResponse(BaseModel):
    id: str | None = None
    created_at: str
    aircraft_id: str
    operating_hours: float
    vibration_level: float
    egt_celsius: float
    ambient_temp_c: float
    risk_probability: float
    risk_tier: str
    rul_hours: float
    maintenance_window: str
    anomalies: list[str] = Field(default_factory=list)
    top_drivers: list[dict[str, Any]] = Field(default_factory=list)
    audit_summary: str


class HealthResponse(BaseModel):
    status: str
    service: str
    database: dict[str, Any]