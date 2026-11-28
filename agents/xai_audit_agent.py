from __future__ import annotations

from typing import Any


class XAIAuditAgent:
    """Builds maintenance directives and readable compliance audit summaries from XAI drivers."""

    @staticmethod
    def resolve_maintenance_window(risk_tier: str, rul_hours: float) -> str:
        if risk_tier == "CRITICAL" or rul_hours < 48.0:
            return "Immediate Action (< 48 Hours)"
        if risk_tier == "ELEVATED" or rul_hours <= 336.0:
            return "Schedule Within 2 Weeks"
        if risk_tier == "MODERATE":
            return "Routine Next Check"
        return "Nominal / Healthy"

    def build_audit(
        self,
        aircraft_id: str,
        risk_probability: float,
        risk_tier: str,
        rul_hours: float,
        drivers: list[dict[str, Any]],
        anomalies: list[str],
    ) -> dict[str, Any]:
        maintenance_window = self.resolve_maintenance_window(risk_tier, rul_hours)
        top_drivers = drivers[:3]
        driver_text = ", ".join(
            f"{d['label']} ({d['contribution_pct']}%)" for d in top_drivers
        ) or "No dominant stress driver"

        anomaly_text = "; ".join(anomalies) if anomalies else "All telemetry thresholds within normal bounds"
        summary = (
            f"[{aircraft_id}] Risk={risk_probability:.1%} ({risk_tier}) | "
            f"RUL={rul_hours:.1f}h | Window={maintenance_window} | "
            f"Top XAI Drivers: {driver_text} | Telemetry: {anomaly_text}."
        )

        return {
            "maintenance_window": maintenance_window,
            "top_drivers": top_drivers,
            "audit_summary": summary,
        }