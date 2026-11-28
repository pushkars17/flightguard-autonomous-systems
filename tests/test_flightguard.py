from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from agents.orchestrator import FlightGuardOrchestrator
from backend.api import app
from db import database as db_module


def test_sqlite_fallback_save_and_list(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("MONGODB_URI", raising=False)
    db_file = tmp_path / "test_flightguard.db"

    init_info = db_module.init_db(sqlite_path=db_file)
    assert init_info["backend"] == "sqlite"

    saved = db_module.save_audit(
        {
            "aircraft_id": "FG-TEST-01",
            "operating_hours": 1500.0,
            "vibration_level": 1.1,
            "egt_celsius": 610.0,
            "ambient_temp_c": 24.0,
            "risk_probability": 0.14,
            "risk_tier": "NOMINAL",
            "rul_hours": 2400.0,
            "maintenance_window": "Nominal / Healthy",
            "top_drivers": [],
            "audit_summary": "Nominal telemetry check.",
        },
        sqlite_path=db_file,
    )
    assert saved["id"] is not None

    rows = db_module.list_audits(limit=10, sqlite_path=db_file)
    assert len(rows) == 1
    assert rows[0]["aircraft_id"] == "FG-TEST-01"


def test_orchestrator_end_to_end() -> None:
    orchestrator = FlightGuardOrchestrator()
    result = orchestrator.run_audit(
        {
            "aircraft_id": "FG-A350-CRITICAL",
            "operating_hours": 4900.0,
            "vibration_level": 4.2,
            "egt_celsius": 870.0,
            "ambient_temp_c": 45.0,
        }
    )
    assert result["risk_tier"] in {"ELEVATED", "CRITICAL"}
    assert result["rul_hours"] > 0
    assert len(result["top_drivers"]) <= 3
    assert "FG-A350-CRITICAL" in result["audit_summary"]


def test_fastapi_health_and_audit_flow(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("MONGODB_URI", raising=False)
    db_file = tmp_path / "api_test.db"

    original_init = db_module.init_db
    original_save = db_module.save_audit
    original_list = db_module.list_audits

    monkeypatch.setattr(
        "backend.engine.init_db",
        lambda sqlite_path=db_file: original_init(sqlite_path=db_file),
    )
    monkeypatch.setattr(
        "backend.engine.save_audit",
        lambda record, sqlite_path=db_file: original_save(record, sqlite_path=db_file),
    )
    monkeypatch.setattr(
        "backend.engine.list_audits",
        lambda limit=50, risk_tier=None, sqlite_path=db_file: original_list(
            limit=limit, risk_tier=risk_tier, sqlite_path=db_file
        ),
    )

    client = TestClient(app)

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "ok"

    create_res = client.post(
        "/audit",
        json={
            "aircraft_id": "FG-B787-02",
            "operating_hours": 2100.0,
            "vibration_level": 1.45,
            "egt_celsius": 640.0,
            "ambient_temp_c": 26.0,
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["aircraft_id"] == "FG-B787-02"

    list_res = client.get("/audits?limit=10")
    assert list_res.status_code == 200
    audits = list_res.json()
    assert any(item["aircraft_id"] == "FG-B787-02" for item in audits)