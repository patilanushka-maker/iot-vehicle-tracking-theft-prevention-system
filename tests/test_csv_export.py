"""Unit tests for Phase 9 in-memory CSV export functionality."""

import csv
import io
from pathlib import Path

from vehicle_tracking.app import MAX_MAP_HISTORY_RECORDS, parse_valid_map_records
from vehicle_tracking.data_manager import (
    CSV_COLUMNS,
    export_tracking_history_csv,
    load_tracking_history,
    save_tracking_record,
)


def _record(
    *,
    timestamp: str,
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
    """Create a deterministic 12-field tracking record for export tests."""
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


def test_export_preserves_exact_12_column_names_and_order(tmp_path: Path) -> None:
    csv_path = tmp_path / "history.csv"
    save_tracking_record(_record(timestamp="2026-12-17T10:00:00+00:00"), file_path=csv_path)

    exported = export_tracking_history_csv(file_path=csv_path)
    reader = csv.reader(io.StringIO(exported))
    header = next(reader)

    assert tuple(header) == CSV_COLUMNS


def test_export_multiple_records_matches_saved_records(tmp_path: Path) -> None:
    csv_path = tmp_path / "history.csv"
    save_tracking_record(
        _record(timestamp="2026-12-17T10:00:00+00:00", speed=0.0, movement_status="PARKED"),
        file_path=csv_path,
    )
    save_tracking_record(
        _record(
            timestamp="2026-12-17T10:05:00+00:00",
            latitude=18.5504,
            speed=58.5,
            movement_status="MOVING",
            geofence_status="OUTSIDE",
            distance_from_center_km=3.3358,
            alert_status="ALERT",
            alert_count=2,
            alert_types=["UNEXPECTED_MOVEMENT", "GEOFENCE_EXIT"],
        ),
        file_path=csv_path,
    )

    saved = load_tracking_history(file_path=csv_path)
    exported = export_tracking_history_csv(file_path=csv_path)
    exported_rows = list(csv.DictReader(io.StringIO(exported)))

    assert exported_rows == saved
    assert len(exported_rows) == 2
    assert exported_rows[0]["alert_types"] == ""
    assert exported_rows[1]["alert_types"] == "UNEXPECTED_MOVEMENT, GEOFENCE_EXIT"


def test_export_empty_csv_file_returns_empty_string(tmp_path: Path) -> None:
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("", encoding="utf-8")

    assert export_tracking_history_csv(file_path=empty_csv) == ""


def test_export_header_only_csv_file_returns_empty_string(tmp_path: Path) -> None:
    header_only = tmp_path / "header_only.csv"
    header_only.write_text(",".join(CSV_COLUMNS) + "\n", encoding="utf-8")

    assert export_tracking_history_csv(file_path=header_only) == ""


def test_export_missing_csv_file_returns_empty_string_without_creating_file(
    tmp_path: Path,
) -> None:
    missing_csv = tmp_path / "missing.csv"
    assert export_tracking_history_csv(file_path=missing_csv) == ""
    assert not missing_csv.exists()


def test_export_does_not_modify_original_csv_or_create_extra_files(
    tmp_path: Path,
) -> None:
    csv_path = tmp_path / "history.csv"
    save_tracking_record(_record(timestamp="2026-12-17T10:00:00+00:00"), file_path=csv_path)

    before_bytes = csv_path.read_bytes()
    before_files = sorted(p.name for p in tmp_path.iterdir())

    exported = export_tracking_history_csv(file_path=csv_path)
    assert exported != ""

    after_bytes = csv_path.read_bytes()
    after_files = sorted(p.name for p in tmp_path.iterdir())

    assert before_bytes == after_bytes
    assert before_files == after_files == ["history.csv"]


def test_export_includes_all_records_beyond_map_500_record_limit(
    tmp_path: Path,
) -> None:
    csv_path = tmp_path / "large_history.csv"
    total_records = MAX_MAP_HISTORY_RECORDS + 5  # 505 records

    with csv_path.open(mode="w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for idx in range(total_records):
            hours = 10 + (idx // 3600)
            minutes = (idx % 3600) // 60
            seconds = idx % 60
            writer.writerow(
                _record(
                    timestamp=f"2026-12-17T{hours:02d}:{minutes:02d}:{seconds:02d}+00:00",
                    latitude=round(18.5204 + (idx * 0.00001), 6),
                )
            )

    loaded = load_tracking_history(file_path=csv_path)
    map_records = parse_valid_map_records(loaded, max_records=MAX_MAP_HISTORY_RECORDS)
    exported = export_tracking_history_csv(file_path=csv_path)
    exported_rows = list(csv.DictReader(io.StringIO(exported)))

    assert len(map_records) == MAX_MAP_HISTORY_RECORDS
    assert len(exported_rows) == total_records
    assert exported_rows == loaded
