from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from agents.telemetry_agent import TelemetryMonitoringAgent
from agents.xai_audit_agent import XAIAuditAgent
from ml_models.rul_estimator import RULEstimator
from ml_models.stacking_ensemble_engine import StackingRiskEnsemble
from ml_models.xai_explainer import XAIAttributionEngine


class FlightGuardOrchestrator:
    """Coordinates ML models and monitoring/audit agents into a single unified payload."""

    def __init__(
        self,
        ensemble: StackingRiskEnsemble | None = None,
        rul_estimator: RULEstimator | None = None,
        xai_engine: XAIAttributionEngine | None = None,
        telemetry_agent: TelemetryMonitoringAgent | None = None,
        audit_agent: XAIAuditAgent | None = None,
    ) -> None:
        self.ensemble = ensemble or StackingRiskEnsemble()
        self.rul_estimator = rul_estimator or RULEstimator()
        self.xai_engine = xai_engine or XAIAttributionEngine()
        self.telemetry_agent = telemetry_agent or TelemetryMonitoringAgent()
        self.audit_agent = audit_agent or XAIAuditAgent()

    def run_audit(self, payload: dict[str, Any]) -> dict[str, Any]:
        aircraft_id = str(payload["aircraft_id"]).strip()
        telemetry = {
            "operating_hours": float(payload["operating_hours"]),
            "vibration_level": float(payload["vibration_level"]),
            "egt_celsius": float(payload["egt_celsius"]),
            "ambient_temp_c": float(payload["ambient_temp_c"]),
        }

        risk_probability = self.ensemble.predict_risk_probability(telemetry)
        rul_hours = self.rul_estimator.estimate_rul_hours(telemetry, risk_probability)
        drivers = self.xai_engine.explain(telemetry, risk_probability)

        telemetry_report = self.telemetry_agent.inspect(telemetry, risk_probability)
        audit_report = self.audit_agent.build_audit(
            aircraft_id=aircraft_id,
            risk_probability=risk_probability,
            risk_tier=telemetry_report["risk_tier"],
            rul_hours=rul_hours,
            drivers=drivers,
            anomalies=telemetry_report["anomalies"],
        )

        return {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "aircraft_id": aircraft_id,
            "operating_hours": telemetry["operating_hours"],
            "vibration_level": telemetry["vibration_level"],
            "egt_celsius": telemetry["egt_celsius"],
            "ambient_temp_c": telemetry["ambient_temp_c"],
            "risk_probability": risk_probability,
            "risk_tier": telemetry_report["risk_tier"],
            "rul_hours": rul_hours,
            "maintenance_window": audit_report["maintenance_window"],
            "anomalies": telemetry_report["anomalies"],
            "top_drivers": audit_report["top_drivers"],
            "audit_summary": audit_report["audit_summary"],
        }