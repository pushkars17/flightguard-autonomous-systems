from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.engine import FlightGuardEngine
from backend.schemas import HealthResponse, TelemetryAuditRequest, TelemetryAuditResponse

app = FastAPI(
    title="FlightGuard Autonomous Systems API",
    version="1.0.0",
    description="Aerospace telemetry monitoring, predictive maintenance RUL, XAI attribution, and multi-agent compliance audit API.",
)

allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "*").strip()
allowed_origins = (
    ["*"]
    if allowed_origins_env == "*"
    else [origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = FlightGuardEngine()


@app.get("/", response_model=HealthResponse)
def root() -> dict[str, Any]:
    return engine.check_health()


@app.get("/health", response_model=HealthResponse)
def health() -> dict[str, Any]:
    return engine.check_health()


@app.post("/audit", response_model=TelemetryAuditResponse, status_code=201)
def create_audit(payload: TelemetryAuditRequest) -> dict[str, Any]:
    try:
        return engine.run_and_store_audit(payload)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Audit execution failed: {exc}") from exc


@app.get("/audits", response_model=list[TelemetryAuditResponse])
def get_audits(
    limit: int = Query(default=50, ge=1, le=500),
    risk_tier: str | None = Query(default=None),
) -> list[dict[str, Any]]:
    try:
        return engine.get_recent_audits(limit=limit, risk_tier=risk_tier)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load audits: {exc}") from exc