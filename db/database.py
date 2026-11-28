from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SQLITE_PATH = BASE_DIR / "flightguard.db"
DEFAULT_COLLECTION = "telemetry_audits"


def get_mongodb_uri() -> str:
    return os.getenv("MONGODB_URI", "").strip()


def get_mongo_db_name() -> str:
    return os.getenv("MONGO_DB_NAME", "flightguard_db").strip() or "flightguard_db"


def _get_mongo_collection():
    uri = get_mongodb_uri()
    if not uri:
        return None
    try:
        from pymongo import MongoClient
    except ImportError as exc:
        raise RuntimeError(
            "MONGODB_URI is set, but 'pymongo' is not installed. Install it via `pip install pymongo`."
        ) from exc

    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[get_mongo_db_name()]
    return client, db[DEFAULT_COLLECTION]


def init_db(sqlite_path: Path = DEFAULT_SQLITE_PATH) -> dict[str, Any]:
    if get_mongodb_uri():
        client, collection = _get_mongo_collection()
        try:
            client.admin.command("ping")
            collection.create_index([("created_at", -1)])
            collection.create_index([("risk_tier", 1)])
            collection.create_index([("aircraft_id", 1)])
            return {
                "backend": "mongodb",
                "database": get_mongo_db_name(),
                "collection": DEFAULT_COLLECTION,
                "status": "connected",
            }
        finally:
            client.close()

    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(sqlite_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS telemetry_audits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                aircraft_id TEXT NOT NULL,
                operating_hours REAL NOT NULL,
                vibration_level REAL NOT NULL,
                egt_celsius REAL NOT NULL,
                ambient_temp_c REAL NOT NULL,
                risk_probability REAL NOT NULL,
                risk_tier TEXT NOT NULL,
                rul_hours REAL NOT NULL,
                maintenance_window TEXT NOT NULL,
                top_drivers_json TEXT NOT NULL,
                audit_summary TEXT NOT NULL
            )
            """
        )
        conn.commit()

    return {
        "backend": "sqlite",
        "path": str(sqlite_path),
        "table": DEFAULT_COLLECTION,
        "status": "ready",
    }


def save_audit(record: dict[str, Any], sqlite_path: Path = DEFAULT_SQLITE_PATH) -> dict[str, Any]:
    created_at = record.get("created_at") or datetime.now(timezone.utc).isoformat()
    top_drivers = record.get("top_drivers", [])

    payload = {
        "created_at": created_at,
        "aircraft_id": str(record["aircraft_id"]),
        "operating_hours": float(record["operating_hours"]),
        "vibration_level": float(record["vibration_level"]),
        "egt_celsius": float(record["egt_celsius"]),
        "ambient_temp_c": float(record["ambient_temp_c"]),
        "risk_probability": float(record["risk_probability"]),
        "risk_tier": str(record["risk_tier"]),
        "rul_hours": float(record["rul_hours"]),
        "maintenance_window": str(record["maintenance_window"]),
        "top_drivers": top_drivers,
        "audit_summary": str(record["audit_summary"]),
    }

    if get_mongodb_uri():
        client, collection = _get_mongo_collection()
        try:
            doc = dict(payload)
            inserted = collection.insert_one(doc)
            return {**payload, "id": str(inserted.inserted_id)}
        finally:
            client.close()

    init_db(sqlite_path)
    with sqlite3.connect(sqlite_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO telemetry_audits (
                created_at, aircraft_id, operating_hours, vibration_level,
                egt_celsius, ambient_temp_c, risk_probability, risk_tier,
                rul_hours, maintenance_window, top_drivers_json, audit_summary
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["created_at"],
                payload["aircraft_id"],
                payload["operating_hours"],
                payload["vibration_level"],
                payload["egt_celsius"],
                payload["ambient_temp_c"],
                payload["risk_probability"],
                payload["risk_tier"],
                payload["rul_hours"],
                payload["maintenance_window"],
                json.dumps(top_drivers),
                payload["audit_summary"],
            ),
        )
        conn.commit()
        row_id = cursor.lastrowid

    return {**payload, "id": str(row_id)}


def list_audits(
    limit: int = 50,
    risk_tier: str | None = None,
    sqlite_path: Path = DEFAULT_SQLITE_PATH,
) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 500))
    tier_filter = (
        risk_tier.strip()
        if risk_tier and risk_tier.strip().upper() != "ALL"
        else None
    )

    if get_mongodb_uri():
        client, collection = _get_mongo_collection()
        try:
            query: dict[str, Any] = {}
            if tier_filter:
                query["risk_tier"] = tier_filter

            cursor = (
                collection.find(query)
                .sort("_id", -1)
                .limit(safe_limit)
            )
            items: list[dict[str, Any]] = []
            for doc in cursor:
                items.append(
                    {
                        "id": str(doc.get("_id")),
                        "created_at": doc.get("created_at", ""),
                        "aircraft_id": doc.get("aircraft_id", ""),
                        "operating_hours": float(doc.get("operating_hours", 0.0)),
                        "vibration_level": float(doc.get("vibration_level", 0.0)),
                        "egt_celsius": float(doc.get("egt_celsius", 0.0)),
                        "ambient_temp_c": float(doc.get("ambient_temp_c", 0.0)),
                        "risk_probability": float(doc.get("risk_probability", 0.0)),
                        "risk_tier": doc.get("risk_tier", "NOMINAL"),
                        "rul_hours": float(doc.get("rul_hours", 0.0)),
                        "maintenance_window": doc.get("maintenance_window", "Nominal / Healthy"),
                        "top_drivers": doc.get("top_drivers", []),
                        "audit_summary": doc.get("audit_summary", ""),
                    }
                )
            return items
        finally:
            client.close()

    init_db(sqlite_path)
    with sqlite3.connect(sqlite_path) as conn:
        conn.row_factory = sqlite3.Row
        if tier_filter:
            rows = conn.execute(
                """
                SELECT * FROM telemetry_audits
                WHERE risk_tier = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (tier_filter, safe_limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM telemetry_audits
                ORDER BY id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()

    results: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        raw_drivers = item.pop("top_drivers_json", "[]")
        try:
            item["top_drivers"] = json.loads(raw_drivers or "[]")
        except json.JSONDecodeError:
            item["top_drivers"] = []
        item["id"] = str(item["id"])
        results.append(item)
    return results