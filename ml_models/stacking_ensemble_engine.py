from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "aircraft_telemetry_dataset.csv"
FEATURE_COLUMNS = [
    "operating_hours",
    "vibration_level",
    "egt_celsius",
    "ambient_temp_c",
]


class StackingRiskEnsemble:
    """Stacking ensemble classifier for aircraft component failure risk probability."""

    def __init__(self, data_path: Path = DEFAULT_DATA_PATH) -> None:
        self.data_path = Path(data_path)
        self.model: Pipeline | None = None
        self._fit_from_dataset_or_synthetic()

    @staticmethod
    def _series_or_default(df: pd.DataFrame, col: str, default: float) -> pd.Series:
        if col in df.columns:
            return pd.to_numeric(df[col], errors="coerce").fillna(default)
        return pd.Series(default, index=df.index, dtype="float64")

    @classmethod
    def _derive_target(cls, df: pd.DataFrame) -> pd.Series:
        for col in ("failure", "target", "risk_label", "is_failure", "label"):
            if col in df.columns:
                series = cls._series_or_default(df, col, 0.0)
                return (series > 0).astype(int)

        op_h = cls._series_or_default(df, "operating_hours", 1000.0)
        vib = cls._series_or_default(df, "vibration_level", 1.0)
        egt = cls._series_or_default(df, "egt_celsius", 600.0)
        amb = cls._series_or_default(df, "ambient_temp_c", 25.0)

        stress_score = (
            (op_h / 5000.0) * 0.30
            + (vib / 5.0) * 0.35
            + ((egt - 500.0) / 350.0) * 0.25
            + ((amb - 15.0) / 45.0) * 0.10
        )
        return (stress_score >= 0.72).astype(int)

    @classmethod
    def _extract_features(cls, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        col_aliases = {
            "operating_hours": ["operating_hours", "flight_hours", "hours", "op_hours"],
            "vibration_level": ["vibration_level", "vibration", "vib_level", "engine_vibration"],
            "egt_celsius": ["egt_celsius", "egt", "exhaust_gas_temp", "turbine_temp"],
            "ambient_temp_c": ["ambient_temp_c", "ambient_temp", "outside_temp", "temp_c"],
        }
        defaults = {
            "operating_hours": 1800.0,
            "vibration_level": 1.6,
            "egt_celsius": 640.0,
            "ambient_temp_c": 26.0,
        }
        numeric_cols = list(df.select_dtypes(include=[np.number]).columns)

        for target_col, aliases in col_aliases.items():
            matched = next((c for c in aliases if c in df.columns), None)
            if matched is not None:
                out[target_col] = cls._series_or_default(df, matched, defaults[target_col])
            else:
                idx = FEATURE_COLUMNS.index(target_col)
                if idx < len(numeric_cols):
                    out[target_col] = cls._series_or_default(
                        df, numeric_cols[idx], defaults[target_col]
                    )
                else:
                    out[target_col] = pd.Series(
                        defaults[target_col], index=df.index, dtype="float64"
                    )
        return out[FEATURE_COLUMNS]

    def _build_pipeline(self) -> Pipeline:
        estimators = [
            ("rf", RandomForestClassifier(n_estimators=60, max_depth=8, random_state=42)),
            ("gb", GradientBoostingClassifier(n_estimators=60, max_depth=3, random_state=42)),
        ]
        stacker = StackingClassifier(
            estimators=estimators,
            final_estimator=LogisticRegression(max_iter=500),
            cv=3,
        )
        return Pipeline(
            [
                ("scaler", StandardScaler()),
                ("stacker", stacker),
            ]
        )

    def _fit_from_dataset_or_synthetic(self) -> None:
        if self.data_path.exists():
            raw_df = pd.read_csv(self.data_path)
            if len(raw_df) >= 20:
                sample_df = raw_df.head(4000).copy()
                X = self._extract_features(sample_df)
                y = self._derive_target(sample_df)
                if y.nunique() >= 2:
                    pipe = self._build_pipeline()
                    pipe.fit(X, y)
                    self.model = pipe
                    return

        rng = np.random.default_rng(42)
        n = 300
        X_syn = pd.DataFrame(
            {
                "operating_hours": rng.uniform(200, 6500, n),
                "vibration_level": rng.uniform(0.3, 6.5, n),
                "egt_celsius": rng.uniform(480, 920, n),
                "ambient_temp_c": rng.uniform(-15, 50, n),
            }
        )
        y_syn = self._derive_target(X_syn)
        pipe = self._build_pipeline()
        pipe.fit(X_syn, y_syn)
        self.model = pipe

    def predict_risk_probability(self, telemetry: dict[str, Any]) -> float:
        row = pd.DataFrame(
            [
                {
                    "operating_hours": float(telemetry["operating_hours"]),
                    "vibration_level": float(telemetry["vibration_level"]),
                    "egt_celsius": float(telemetry["egt_celsius"]),
                    "ambient_temp_c": float(telemetry["ambient_temp_c"]),
                }
            ]
        )
        if self.model is not None:
            prob = float(self.model.predict_proba(row)[0][1])
            return round(max(0.0, min(1.0, prob)), 4)

        fallback = (
            0.25 * min(1.0, float(telemetry["operating_hours"]) / 5000.0)
            + 0.35 * min(1.0, float(telemetry["vibration_level"]) / 5.0)
            + 0.25 * max(0.0, min(1.0, (float(telemetry["egt_celsius"]) - 500.0) / 350.0))
            + 0.15 * max(0.0, min(1.0, (float(telemetry["ambient_temp_c"]) - 15.0) / 45.0))
        )
        return round(max(0.0, min(1.0, fallback)), 4)