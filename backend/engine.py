from __future__ import annotations

from typing import Any

from agents.orchestrator import FlightGuardOrchestrator
from backend.schemas import TelemetryAuditRequest
from db.database import init_db, list_audits, save_audit


class FlightGuardEngine:
    """Service layer connecting the multi-agent ML orchestrator with the database."""

    def __init__(self, orchestrator: FlightGuardOrchestrator | None = None) -> None:
        self.orchestrator = orchestrator or FlightGuardOrchestrator()

    def check_health(self) -> dict[str, Any]:
        db_info = init_db()
        return {
            "status": "ok",
            "service": "flightguard-autonomous-systems",
            "database": db_info,
        }

    def run_and_store_audit(self, request_data: TelemetryAuditRequest) -> dict[str, Any]:
        payload = request_data.model_dump()
        audit_result = self.orchestrator.run_audit(payload)
        saved = save_audit(audit_result)
        saved.setdefault("anomalies", audit_result.get("anomalies", []))
        return saved

    def get_recent_audits(self, limit: int = 50, risk_tier: str | None = None) -> list[dict[str, Any]]:
        return list_audits(limit=limit, risk_tier=risk_tier)