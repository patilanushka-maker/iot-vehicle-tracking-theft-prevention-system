"""Unit tests for Phase 6 local CSV data management module."""

import csv
from pathlib import Path

import pytest

from vehicle_tracking.data_manager import (
    CSV_COLUMNS,
    DEFAULT_HISTORY_FILE,
    load_tracking_history,
    save_tracking_record,
)


def _sample_record(
    *,
    timestamp: str = "2026-12-17T10:30:00+00:00",
    latitude: float = 18.5204,
    longitude: float = 73.8567,
    speed: float = 0.0,
    movement_status: str = "PARKED",
    geofence_status: str = "INSIDE",
    distance_from_center_km: float = 0.0,
    geofence_radius_km: float = 2.0,
    security_status: str = "ARMED",
    alert_status: str = "NORMAL",
    alert_count: int = 0,
    alert_types: object = "",
) -> dict[str, object]:
    """Return a valid 12-field vehicle tracking record dictionary."""
    return {
        "timestamp": timestamp,
        "latitude": latitude,
        "longitude": longitude,
        "speed": speed,
        "movement_status": movement_status,
        "geofence_status": geofence_status,
        "distance_from_center_km": distance_from_center_km,
        "geofence_radius_km": geofence_radius_km,
        "security_status": security_status,
        "alert_status": alert_status,
        "alert_count": alert_count,
        "alert_types": alert_types,
    }


def test_default_history_file_points_to_data_directory() -> None:
    assert DEFAULT_HISTORY_FILE == Path("data") / "vehicle_tracking_history.csv"


def test_save_creates_new_csv_with_exact_column_headers_and_order(tmp_path: Path) -> None:
    csv_path = tmp_path / "tracking.csv"
    record = _sample_record()

    written_path = save_tracking_record(record, file_path=csv_path)
    assert written_path == csv_path
    assert csv_path.exists()

    with csv_path.open(mode="r", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows = list(reader)

    assert tuple(header) == CSV_COLUMNS
    assert len(rows) == 1


def test_save_appends_multiple_records_preserving_earlier_ones(tmp_path: Path) -> None:
    csv_path = tmp_path / "tracking.csv"
    first = _sample_record(timestamp="2026-12-17T10:30:00+00:00", speed=0.0, movement_status="PARKED")
    second = _sample_record(
        timestamp="2026-12-17T10:35:00+00:00",
        latitude=18.5504,
        speed=58.5,
        movement_status="MOVING",
        geofence_status="OUTSIDE",
        distance_from_center_km=3.3358,
        security_status="ARMED",
        alert_status="ALERT",
        alert_count=2,
        alert_types=["UNEXPECTED_MOVEMENT", "GEOFENCE_EXIT"],
    )

    save_tracking_record(first, file_path=csv_path)
    save_tracking_record(second, file_path=csv_path)

    # Confirm header was written only once
    lines = csv_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3

    loaded = load_tracking_history(file_path=csv_path)
    assert len(loaded) == 2
    assert loaded[0]["timestamp"] == "2026-12-17T10:30:00+00:00"
    assert loaded[0]["alert_types"] == ""
    assert loaded[1]["timestamp"] == "2026-12-17T10:35:00+00:00"
    assert loaded[1]["alert_types"] == "UNEXPECTED_MOVEMENT, GEOFENCE_EXIT"
    assert loaded[1]["alert_count"] == "2"


def test_load_preserves_values_as_strings_and_does_not_modify_file(tmp_path: Path) -> None:
    csv_path = tmp_path / "tracking.csv"
    save_tracking_record(_sample_record(), file_path=csv_path)
    before_bytes = csv_path.read_bytes()

    records = load_tracking_history(file_path=csv_path)
    after_bytes = csv_path.read_bytes()

    assert before_bytes == after_bytes
    assert len(records) == 1
    assert all(isinstance(val, str) for val in records[0].values())
    assert records[0]["latitude"] == "18.5204"
    assert records[0]["speed"] == "0.0"
    assert records[0]["alert_count"] == "0"


def test_load_returns_empty_list_for_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.csv"
    assert load_tracking_history(file_path=missing) == []


def test_load_handles_empty_csv_file_safely(tmp_path: Path) -> None:
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")

    assert load_tracking_history(file_path=empty_file) == []


def test_save_creates_missing_parent_directories_and_supports_str_path(tmp_path: Path) -> None:
    nested_path = tmp_path / "nested" / "sub" / "history.csv"
    save_tracking_record(_sample_record(), file_path=str(nested_path))

    assert nested_path.exists()
    assert len(load_tracking_history(file_path=str(nested_path))) == 1


def test_save_rejects_missing_required_fields(tmp_path: Path) -> None:
    csv_path = tmp_path / "tracking.csv"
    incomplete = _sample_record()
    del incomplete["geofence_status"]

    with pytest.raises(ValueError):
        save_tracking_record(incomplete, file_path=csv_path)
    assert not csv_path.exists()


@pytest.mark.parametrize(
    ("field", "bad_value", "exc_type"),
    [
        ("latitude", 95.0, ValueError),
        ("longitude", -185.0, ValueError),
        ("speed", -5.0, ValueError),
        ("speed", 120.0, ValueError),
        ("latitude", True, TypeError),
        ("longitude", False, TypeError),
        ("speed", True, TypeError),
        ("latitude", "18.52", TypeError),
        ("distance_from_center_km", -0.1, ValueError),
        ("distance_from_center_km", float("nan"), ValueError),
        ("distance_from_center_km", True, TypeError),
        ("geofence_radius_km", 0.0, ValueError),
        ("geofence_radius_km", float("inf"), ValueError),
        ("geofence_radius_km", "2.0", TypeError),
    ],
)
def test_save_rejects_invalid_numeric_values(
    tmp_path: Path,
    field: str,
    bad_value: object,
    exc_type: type[Exception],
) -> None:
    csv_path = tmp_path / "tracking.csv"
    record = _sample_record()
    record[field] = bad_value

    with pytest.raises(exc_type):
        save_tracking_record(record, file_path=csv_path)
    assert not csv_path.exists()


@pytest.mark.parametrize(
    ("field", "bad_status"),
    [
        ("movement_status", "IDLE"),
        ("movement_status", None),
        ("geofence_status", "BORDER"),
        ("geofence_status", 1),
        ("security_status", "LOCKED"),
        ("security_status", True),
        ("alert_status", "WARNING"),
        ("alert_status", ""),
    ],
)
def test_save_rejects_invalid_status_values(
    tmp_path: Path,
    field: str,
    bad_status: object,
) -> None:
    csv_path = tmp_path / "tracking.csv"
    record = _sample_record()
    record[field] = bad_status

    with pytest.raises(ValueError):
        save_tracking_record(record, file_path=csv_path)
    assert not csv_path.exists()


@pytest.mark.parametrize(
    ("bad_count", "exc_type"),
    [
        (-1, ValueError),
        (-10, ValueError),
        (1.5, TypeError),
        ("2", TypeError),
        (True, TypeError),
        (False, TypeError),
        (None, TypeError),
    ],
)
def test_save_rejects_invalid_alert_counts(
    tmp_path: Path,
    bad_count: object,
    exc_type: type[Exception],
) -> None:
    csv_path = tmp_path / "tracking.csv"
    record = _sample_record(alert_count=0)
    record["alert_count"] = bad_count

    with pytest.raises(exc_type):
        save_tracking_record(record, file_path=csv_path)
    assert not csv_path.exists()


def test_invalid_file_paths_rejected(tmp_path: Path) -> None:
    record = _sample_record()

    with pytest.raises(ValueError):
        save_tracking_record(record, file_path="")
    with pytest.raises(ValueError):
        save_tracking_record(record, file_path=tmp_path)  # directory, not a file
    with pytest.raises(TypeError):
        save_tracking_record(record, file_path=12345)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        load_tracking_history(file_path=tmp_path)
