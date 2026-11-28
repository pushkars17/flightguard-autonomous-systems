from __future__ import annotations

from typing import Any


class TelemetryMonitoringAgent:
    """Evaluates live telemetry thresholds and classifies risk tier."""

    def inspect(self, telemetry: dict[str, Any], risk_probability: float) -> dict[str, Any]:
        vib = float(telemetry["vibration_level"])
        egt = float(telemetry["egt_celsius"])
        amb = float(telemetry["ambient_temp_c"])
        op_h = float(telemetry["operating_hours"])

        anomalies: list[str] = []
        if vib >= 3.5:
            anomalies.append(f"High vibration ({vib:.2f} mm/s)")
        elif vib >= 2.2:
            anomalies.append(f"Elevated vibration ({vib:.2f} mm/s)")

        if egt >= 820.0:
            anomalies.append(f"Critical EGT thermal load ({egt:.1f} C)")
        elif egt >= 730.0:
            anomalies.append(f"Elevated EGT ({egt:.1f} C)")

        if amb >= 42.0 or amb <= -25.0:
            anomalies.append(f"Extreme ambient temperature ({amb:.1f} C)")

        if op_h >= 4500.0:
            anomalies.append(f"High cumulative airframe hours ({op_h:.0f} h)")

        if risk_probability >= 0.75 or vib >= 3.8 or egt >= 840.0:
            risk_tier = "CRITICAL"
        elif risk_probability >= 0.45 or len(anomalies) >= 2:
            risk_tier = "ELEVATED"
        elif risk_probability >= 0.25 or len(anomalies) == 1:
            risk_tier = "MODERATE"
        else:
            risk_tier = "NOMINAL"

        return {
            "risk_tier": risk_tier,
            "anomalies": anomalies,
            "anomaly_count": len(anomalies),
        }