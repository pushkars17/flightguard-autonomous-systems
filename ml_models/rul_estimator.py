from __future__ import annotations

from typing import Any


class RULEstimator:
    """Estimates Remaining Useful Life (RUL) in flight/operating hours."""

    def estimate_rul_hours(self, telemetry: dict[str, Any], risk_probability: float) -> float:
        op_hours = max(0.0, float(telemetry["operating_hours"]))
        vibration = max(0.0, float(telemetry["vibration_level"]))
        egt = float(telemetry["egt_celsius"])
        ambient = float(telemetry["ambient_temp_c"])

        base_life = max(12.0, 4800.0 - (op_hours * 0.45))

        vib_penalty = max(0.0, vibration - 1.2) * 260.0
        egt_penalty = max(0.0, egt - 650.0) * 4.2
        amb_penalty = max(0.0, ambient - 32.0) * 14.0
        risk_multiplier = max(0.05, 1.0 - (0.85 * float(risk_probability)))

        estimated = (base_life * risk_multiplier) - vib_penalty - egt_penalty - amb_penalty

        if float(risk_probability) >= 0.80:
            estimated = min(estimated, 36.0)
        elif float(risk_probability) >= 0.55:
            estimated = min(estimated, 280.0)

        return round(max(1.0, estimated), 1)