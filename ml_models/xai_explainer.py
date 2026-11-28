from __future__ import annotations

from typing import Any


class XAIAttributionEngine:
    """Computes local feature attribution scores for telemetry risk."""

    BASELINES = {
        "operating_hours": 1500.0,
        "vibration_level": 1.2,
        "egt_celsius": 620.0,
        "ambient_temp_c": 25.0,
    }
    SCALES = {
        "operating_hours": 3500.0,
        "vibration_level": 3.5,
        "egt_celsius": 240.0,
        "ambient_temp_c": 30.0,
    }
    LABELS = {
        "operating_hours": "Airframe Operating Hours",
        "vibration_level": "Turbine Vibration Level",
        "egt_celsius": "Exhaust Gas Temperature (EGT)",
        "ambient_temp_c": "Ambient Temperature",
    }

    def explain(self, telemetry: dict[str, Any], risk_probability: float) -> list[dict[str, Any]]:
        raw_impacts: dict[str, float] = {}
        for key in ("operating_hours", "vibration_level", "egt_celsius", "ambient_temp_c"):
            val = float(telemetry[key])
            delta = (val - self.BASELINES[key]) / self.SCALES[key]
            raw_impacts[key] = round(delta, 4)

        total_abs = sum(abs(v) for v in raw_impacts.values()) or 1.0
        drivers: list[dict[str, Any]] = []
        for key, impact in raw_impacts.items():
            share_pct = round((abs(impact) / total_abs) * 100.0, 1)
            direction = "elevates_risk" if impact >= 0 else "reduces_risk"
            drivers.append(
                {
                    "feature": key,
                    "label": self.LABELS[key],
                    "value": float(telemetry[key]),
                    "attribution_score": impact,
                    "contribution_pct": share_pct,
                    "direction": direction,
                    "risk_probability": float(risk_probability),
                }
            )

        drivers.sort(key=lambda item: abs(item["attribution_score"]), reverse=True)
        return drivers