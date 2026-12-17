"""Local CSV data persistence and loading module.

Saves combined vehicle tracking records (GPS reading, geofence evaluation, and
security alert summary) to a local CSV file using Python's built-in ``csv``
module, and loads saved tracking history back as a list of dictionaries.

Note:
    Storage is strictly local (default: ``data/vehicle_tracking_history.csv``)
    and does not synchronize with any database or cloud service.
"""

from __future__ import annotations

import csv
import io
import math
from pathlib import Path
from typing import Any

from vehicle_tracking.geofence import GEOFENCE_INSIDE, GEOFENCE_OUTSIDE
from vehicle_tracking.theft_detector import (
    ALERT_STATUS_ALERT,
    ALERT_STATUS_NORMAL,
    SECURITY_ARMED,
    SECURITY_DISARMED,
)
from vehicle_tracking.vehicle_monitor import (
    STATUS_MOVING,
    STATUS_PARKED,
    validate_coordinates,
    validate_speed,
    validate_timestamp,
)

DEFAULT_HISTORY_FILE: Path = Path("data") / "vehicle_tracking_history.csv"

CSV_COLUMNS: tuple[str, ...] = (
    "timestamp",
    "latitude",
    "longitude",
    "speed",
    "movement_status",
    "geofence_status",
    "distance_from_center_km",
    "geofence_radius_km",
    "security_status",
    "alert_status",
    "alert_count",
    "alert_types",
)

VALID_MOVEMENT_STATUSES: frozenset[str] = frozenset({STATUS_PARKED, STATUS_MOVING})
VALID_GEOFENCE_STATUSES: frozenset[str] = frozenset({GEOFENCE_INSIDE, GEOFENCE_OUTSIDE})
VALID_SECURITY_STATUSES: frozenset[str] = frozenset({SECURITY_ARMED, SECURITY_DISARMED})
VALID_ALERT_STATUSES: frozenset[str] = frozenset({ALERT_STATUS_NORMAL, ALERT_STATUS_ALERT})


def _resolve_file_path(file_path: str | Path | None) -> Path:
    """Validate and resolve a CSV file path."""
    if file_path is None:
        return DEFAULT_HISTORY_FILE
    if isinstance(file_path, Path):
        resolved = file_path
    elif isinstance(file_path, str):
        if not file_path.strip():
            raise ValueError("file_path must not be an empty string.")
        resolved = Path(file_path)
    else:
        raise TypeError(
            f"file_path must be a str, pathlib.Path, or None, got {type(file_path).__name__}."
        )

    if resolved.exists() and resolved.is_dir():
        raise ValueError(f"file_path must point to a file, not a directory: {resolved}")
    return resolved


def _validate_finite_float(
    value: Any,
    name: str,
    *,
    allow_zero: bool = True,
) -> float:
    """Validate a finite numeric value (rejecting bools, strings, NaN, and inf)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a numeric value, got {type(value).__name__}.")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"{name} must be a finite number.")
    if allow_zero and numeric < 0.0:
        raise ValueError(f"{name} must be non-negative, got {numeric}.")
    if not allow_zero and numeric <= 0.0:
        raise ValueError(f"{name} must be greater than 0, got {numeric}.")
    return round(numeric, 4)


def _validate_choice(value: Any, valid_values: frozenset[str], name: str) -> str:
    """Validate that a status string is one of the allowed choices."""
    if not isinstance(value, str) or value not in valid_values:
        raise ValueError(
            f"{name} must be one of {sorted(valid_values)}, got {value!r}."
        )
    return value


def _validate_alert_count(alert_count: Any) -> int:
    """Validate that alert_count is a non-negative integer (not a bool)."""
    if isinstance(alert_count, bool) or not isinstance(alert_count, int):
        raise TypeError(
            f"alert_count must be an integer, got {type(alert_count).__name__}."
        )
    if alert_count < 0:
        raise ValueError(f"alert_count must be non-negative, got {alert_count}.")
    return alert_count


def _format_alert_types(alert_types: Any) -> str:
    """Convert alert types into a readable comma-separated string or empty string."""
    if alert_types is None or alert_types == "":
        return ""
    if isinstance(alert_types, str):
        parts = [part.strip() for part in alert_types.split(",") if part.strip()]
        return ", ".join(parts)
    if isinstance(alert_types, (list, tuple)):
        formatted: list[str] = []
        for item in alert_types:
            if not isinstance(item, str) or not item.strip():
                raise ValueError(
                    f"Each entry in alert_types must be a non-empty string, got {item!r}."
                )
            formatted.append(item.strip())
        return ", ".join(formatted)
    raise TypeError(
        "alert_types must be a string, list/tuple of strings, or None, "
        f"got {type(alert_types).__name__}."
    )


def _validate_tracking_record(record: Any) -> dict[str, Any]:
    """Validate a tracking record dictionary and return an ordered row dict."""
    if not isinstance(record, dict):
        raise TypeError(
            f"record must be a dictionary, got {type(record).__name__}."
        )

    missing = [column for column in CSV_COLUMNS if column not in record]
    if missing:
        raise ValueError(
            f"record is missing required fields: {', '.join(missing)}."
        )

    valid_timestamp = validate_timestamp(record["timestamp"])
    valid_lat, valid_lon = validate_coordinates(record["latitude"], record["longitude"])
    valid_speed = validate_speed(record["speed"])
    valid_movement = _validate_choice(
        record["movement_status"], VALID_MOVEMENT_STATUSES, "movement_status"
    )
    valid_geofence = _validate_choice(
        record["geofence_status"], VALID_GEOFENCE_STATUSES, "geofence_status"
    )
    valid_distance = _validate_finite_float(
        record["distance_from_center_km"], "distance_from_center_km", allow_zero=True
    )
    valid_radius = _validate_finite_float(
        record["geofence_radius_km"], "geofence_radius_km", allow_zero=False
    )
    valid_security = _validate_choice(
        record["security_status"], VALID_SECURITY_STATUSES, "security_status"
    )
    valid_alert_status = _validate_choice(
        record["alert_status"], VALID_ALERT_STATUSES, "alert_status"
    )
    valid_alert_count = _validate_alert_count(record["alert_count"])
    formatted_alert_types = _format_alert_types(record["alert_types"])

    return {
        "timestamp": valid_timestamp,
        "latitude": valid_lat,
        "longitude": valid_lon,
        "speed": valid_speed,
        "movement_status": valid_movement,
        "geofence_status": valid_geofence,
        "distance_from_center_km": valid_distance,
        "geofence_radius_km": valid_radius,
        "security_status": valid_security,
        "alert_status": valid_alert_status,
        "alert_count": valid_alert_count,
        "alert_types": formatted_alert_types,
    }


def save_tracking_record(
    record: dict[str, Any],
    file_path: str | Path | None = None,
) -> Path:
    """Validate and append one vehicle tracking record to a local CSV file.

    Creates the parent directory and CSV file if they do not exist, writes the
    header row only for a new or empty file, and appends the record without
    overwriting existing history.

    Args:
        record: Tracking record dictionary containing all 12 ``CSV_COLUMNS``.
        file_path: Optional custom CSV file path (defaults to
            ``data/vehicle_tracking_history.csv``).

    Returns:
        ``pathlib.Path`` pointing to the written CSV file.
    """
    validated_row = _validate_tracking_record(record)
    target_path = _resolve_file_path(file_path)

    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = (not target_path.exists()) or (target_path.stat().st_size == 0)

        with target_path.open(mode="a", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
            if write_header:
                writer.writeheader()
            writer.writerow(validated_row)
    except OSError as exc:
        raise OSError(
            f"Failed to write tracking record to '{target_path}': {exc}"
        ) from exc

    return target_path


def load_tracking_history(
    file_path: str | Path | None = None,
) -> list[dict[str, str]]:
    """Load saved vehicle tracking records from a local CSV file.

    Returns an empty list if the file does not exist or is empty. Preserves
    CSV cell values as strings and never modifies the file.

    Args:
        file_path: Optional custom CSV file path (defaults to
            ``data/vehicle_tracking_history.csv``).

    Returns:
        List of dictionaries representing saved CSV rows.
    """
    target_path = _resolve_file_path(file_path)

    if not target_path.exists() or target_path.stat().st_size == 0:
        return []

    try:
        with target_path.open(mode="r", newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            if not reader.fieldnames:
                return []
            return [dict(row) for row in reader]
    except OSError as exc:
        raise OSError(
            f"Failed to read tracking history from '{target_path}': {exc}"
        ) from exc


def export_tracking_history_csv(
    file_path: str | Path | None = None,
) -> str:
    """Prepare the complete saved tracking history as an in-memory CSV string.

    Reuses ``load_tracking_history()`` and preserves the exact 12-column
    ``CSV_COLUMNS`` header names and order. Returns an empty string if the CSV
    file does not exist or contains no records. Never creates a temporary file
    on disk or modifies the original CSV file.

    Args:
        file_path: Optional custom CSV file path (defaults to
            ``data/vehicle_tracking_history.csv``).

    Returns:
        CSV-formatted string containing the header and all saved records, or
        ``""`` when no records exist.
    """
    records = load_tracking_history(file_path=file_path)
    if not records:
        return ""

    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(records)
    return buffer.getvalue()
