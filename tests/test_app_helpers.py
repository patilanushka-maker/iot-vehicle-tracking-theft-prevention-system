"""Unit tests for non-UI dashboard helper functions in app.py."""

from datetime import datetime, timezone
from pathlib import Path
import random

import pandas as pd

from vehicle_tracking.app import (
    HISTORY_FILE_PATH,
    PROJECT_ROOT,
    build_tracking_record,
    generate_and_save_vehicle_update,
    prepare_history_dataframe,
)
from vehicle_tracking.data_manager import CSV_COLUMNS, load_tracking_history
from vehicle_tracking.geofence import check_geofence, create_geofence
from vehicle_tracking.theft_detector import evaluate_vehicle_security
from vehicle_tracking.vehicle_monitor import create_vehicle_reading


def test_history_file_path_resolves_from_project_root() -> None:
    assert HISTORY_FILE_PATH == PROJECT_ROOT / "data" / "vehicle_tracking_history.csv"


def test_build_tracking_record_with_no_alerts() -> None:
    reading = create_vehicle_reading("2026-12-17T10:30:00+00:00", 18.5204, 73.8567, 0.0)
    gf_result = check_geofence(reading, create_geofence(18.5204, 73.8567, 2.0))
    sec_result = evaluate_vehicle_security(reading, gf_result, security_armed=True)

    record = build_tracking_record(reading, gf_result, sec_result)
    assert tuple(record.keys()) == CSV_COLUMNS
    assert record["alert_status"] == "NORMAL"
    assert record["alert_count"] == 0
    assert record["alert_types"] == ""


def test_build_tracking_record_with_multiple_alerts() -> None:
    reading = create_vehicle_reading("2026-12-17T10:35:00+00:00", 18.5504, 73.8567, 58.5)
    gf_result = check_geofence(reading, create_geofence(18.5204, 73.8567, 2.0))
    sec_result = evaluate_vehicle_security(reading, gf_result, security_armed=True)

    record = build_tracking_record(reading, gf_result, sec_result)
    assert tuple(record.keys()) == CSV_COLUMNS
    assert record["security_status"] == "ARMED"
    assert record["alert_status"] == "ALERT"
    assert record["alert_count"] == 2
    assert record["alert_types"] == "UNEXPECTED_MOVEMENT, GEOFENCE_EXIT"


def test_generate_and_save_vehicle_update_writes_one_record_per_call(tmp_path: Path) -> None:
    csv_path = tmp_path / "dashboard_history.csv"
    dt_1 = datetime(2026, 12, 17, 11, 0, 0, tzinfo=timezone.utc)
    dt_2 = datetime(2026, 12, 17, 11, 1, 0, tzinfo=timezone.utc)

    first = generate_and_save_vehicle_update(
        security_armed=True,
        radius_km=2.5,
        file_path=csv_path,
        rng=random.Random(101),
        dt=dt_1,
    )
    assert first["saved_path"] == csv_path
    assert first["security_result"]["security_status"] == "ARMED"
    assert first["geofence"]["radius_km"] == 2.5
    assert len(load_tracking_history(file_path=csv_path)) == 1

    second = generate_and_save_vehicle_update(
        security_armed=False,
        radius_km=5.0,
        file_path=csv_path,
        rng=random.Random(202),
        dt=dt_2,
    )
    assert second["security_result"]["security_status"] == "DISARMED"
    assert second["geofence"]["radius_km"] == 5.0

    saved_rows = load_tracking_history(file_path=csv_path)
    assert len(saved_rows) == 2
    assert saved_rows[0]["timestamp"] == "2026-12-17T11:00:00+00:00"
    assert saved_rows[1]["timestamp"] == "2026-12-17T11:01:00+00:00"


def test_prepare_history_dataframe_orders_newest_first_and_converts_numeric() -> None:
    raw_records = [
        {
            "timestamp": "2026-12-17T10:00:00+00:00",
            "latitude": "18.5204",
            "longitude": "73.8567",
            "speed": "0.0",
            "movement_status": "PARKED",
            "geofence_status": "INSIDE",
            "distance_from_center_km": "0.0",
            "geofence_radius_km": "2.0",
            "security_status": "ARMED",
            "alert_status": "NORMAL",
            "alert_count": "0",
            "alert_types": "",
        },
        {
            "timestamp": "2026-12-17T10:05:00+00:00",
            "latitude": "18.5504",
            "longitude": "73.8567",
            "speed": "58.5",
            "movement_status": "MOVING",
            "geofence_status": "OUTSIDE",
            "distance_from_center_km": "3.3358",
            "geofence_radius_km": "2.0",
            "security_status": "ARMED",
            "alert_status": "ALERT",
            "alert_count": "2",
            "alert_types": "UNEXPECTED_MOVEMENT, GEOFENCE_EXIT",
        },
    ]

    df = prepare_history_dataframe(raw_records)
    assert list(df["timestamp"]) == [
        "2026-12-17T10:05:00+00:00",
        "2026-12-17T10:00:00+00:00",
    ]
    assert pd.api.types.is_numeric_dtype(df["latitude"])
    assert pd.api.types.is_numeric_dtype(df["speed"])
    assert pd.api.types.is_numeric_dtype(df["alert_count"])
    # Ensure original list was not mutated
    assert isinstance(raw_records[0]["latitude"], str)


def test_prepare_history_dataframe_empty_input() -> None:
    df = prepare_history_dataframe([])
    assert df.empty
    assert tuple(df.columns) == CSV_COLUMNS
