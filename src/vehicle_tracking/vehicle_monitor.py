"""Vehicle state and telemetry monitoring module.

Receives simulated GPS readings, validates telemetry inputs, determines
whether the vehicle is PARKED or MOVING, and returns a structured vehicle
reading dictionary.
"""

from __future__ import annotations

import math
import random
from datetime import datetime
from typing import Any

from vehicle_tracking.gps_simulator import (
    DEFAULT_CENTER_LATITUDE,
    DEFAULT_CENTER_LONGITUDE,
    DEFAULT_COORDINATE_DELTA,
    MAX_LATITUDE,
    MAX_LONGITUDE,
    MAX_SPEED_KMH,
    MIN_LATITUDE,
    MIN_LONGITUDE,
    MIN_SPEED_KMH,
    generate_gps_reading,
)

STATUS_PARKED: str = "PARKED"
STATUS_MOVING: str = "MOVING"

EARTH_RADIUS_KM: float = 6371.0

REQUIRED_GPS_FIELDS: tuple[str, ...] = ("timestamp", "latitude", "longitude", "speed")


def _validate_numeric(value: Any, name: str) -> float:
    """Validate that a value is a finite int/float (excluding bool)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a numeric value, got {type(value).__name__}.")
    numeric_value = float(value)
    if not math.isfinite(numeric_value):
        raise ValueError(f"{name} must be a finite number.")
    return numeric_value


def validate_timestamp(timestamp: Any) -> str:
    """Validate that timestamp is a non-empty ISO 8601 formatted string."""
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("timestamp must be a non-empty ISO 8601 string.")
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid ISO 8601 timestamp: {timestamp!r}") from exc
    return timestamp


def validate_coordinates(latitude: Any, longitude: Any) -> tuple[float, float]:
    """Validate that latitude and longitude are within valid geographic bounds."""
    lat = _validate_numeric(latitude, "latitude")
    lon = _validate_numeric(longitude, "longitude")

    if not (MIN_LATITUDE <= lat <= MAX_LATITUDE):
        raise ValueError(
            f"latitude must be between {MIN_LATITUDE} and {MAX_LATITUDE}, got {lat}."
        )
    if not (MIN_LONGITUDE <= lon <= MAX_LONGITUDE):
        raise ValueError(
            f"longitude must be between {MIN_LONGITUDE} and {MAX_LONGITUDE}, got {lon}."
        )

    return round(lat, 6), round(lon, 6)


def validate_speed(speed: Any) -> float:
    """Validate that vehicle speed is within [0.0, 100.0] km/h."""
    numeric_speed = _validate_numeric(speed, "speed")
    if numeric_speed < MIN_SPEED_KMH or numeric_speed > MAX_SPEED_KMH:
        raise ValueError(
            f"speed must be between {MIN_SPEED_KMH} and {MAX_SPEED_KMH} km/h, got {numeric_speed}."
        )
    return round(numeric_speed, 2)


def determine_movement_status(speed: float) -> str:
    """Determine vehicle movement status from speed in km/h.

    Returns:
        ``"PARKED"`` when speed is 0 km/h, otherwise ``"MOVING"``.
    """
    validated_speed = validate_speed(speed)
    return STATUS_PARKED if validated_speed == 0.0 else STATUS_MOVING


def create_vehicle_reading(
    timestamp: str,
    latitude: float,
    longitude: float,
    speed: float,
) -> dict[str, Any]:
    """Validate telemetry inputs and return a structured vehicle reading dictionary."""
    valid_timestamp = validate_timestamp(timestamp)
    valid_lat, valid_lon = validate_coordinates(latitude, longitude)
    valid_speed = validate_speed(speed)
    movement_status = determine_movement_status(valid_speed)

    return {
        "timestamp": valid_timestamp,
        "latitude": valid_lat,
        "longitude": valid_lon,
        "speed": valid_speed,
        "movement_status": movement_status,
    }


def process_gps_reading(gps_reading: dict[str, Any]) -> dict[str, Any]:
    """Convert a raw GPS reading dictionary into a validated vehicle reading.

    Args:
        gps_reading: Dictionary containing ``timestamp``, ``latitude``,
            ``longitude``, and ``speed``.

    Returns:
        Structured vehicle reading dictionary with ``movement_status`` added.
    """
    if not isinstance(gps_reading, dict):
        raise TypeError(
            f"gps_reading must be a dictionary, got {type(gps_reading).__name__}."
        )

    missing_fields = [field for field in REQUIRED_GPS_FIELDS if field not in gps_reading]
    if missing_fields:
        raise ValueError(f"Missing required GPS reading fields: {', '.join(missing_fields)}.")

    return create_vehicle_reading(
        timestamp=gps_reading["timestamp"],
        latitude=gps_reading["latitude"],
        longitude=gps_reading["longitude"],
        speed=gps_reading["speed"],
    )


def get_simulated_vehicle_reading(
    center_lat: float = DEFAULT_CENTER_LATITUDE,
    center_lon: float = DEFAULT_CENTER_LONGITUDE,
    delta: float = DEFAULT_COORDINATE_DELTA,
    min_speed: float = MIN_SPEED_KMH,
    max_speed: float = MAX_SPEED_KMH,
    rng: random.Random | None = None,
    dt: datetime | None = None,
) -> dict[str, Any]:
    """Generate a simulated GPS reading and return a structured vehicle reading."""
    raw_reading = generate_gps_reading(
        center_lat=center_lat,
        center_lon=center_lon,
        delta=delta,
        min_speed=min_speed,
        max_speed=max_speed,
        rng=rng,
        dt=dt,
    )
    return process_gps_reading(raw_reading)


def _require_reading_dict(reading: Any, label: str) -> dict[str, Any]:
    """Ensure a reading input is a dictionary."""
    if not isinstance(reading, dict):
        raise TypeError(f"{label} must be a dictionary, got {type(reading).__name__}.")
    return reading


def _extract_coordinates(reading: Any, label: str) -> tuple[float, float]:
    """Extract and validate latitude and longitude from a reading dictionary."""
    data = _require_reading_dict(reading, label)
    missing = [field for field in ("latitude", "longitude") if field not in data]
    if missing:
        raise ValueError(f"{label} is missing required fields: {', '.join(missing)}.")
    return validate_coordinates(data["latitude"], data["longitude"])


def _parse_aware_timestamp(reading: Any, label: str) -> datetime:
    """Extract and parse a timezone-aware ISO 8601 timestamp from a reading."""
    data = _require_reading_dict(reading, label)
    if "timestamp" not in data:
        raise ValueError(f"{label} is missing required field: timestamp.")
    raw_timestamp = validate_timestamp(data["timestamp"])
    parsed = datetime.fromisoformat(raw_timestamp.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(
            f"{label} timestamp must be timezone-aware (include a UTC offset or 'Z'): "
            f"{raw_timestamp!r}"
        )
    return parsed


def calculate_distance_km(
    previous_reading: dict[str, Any],
    current_reading: dict[str, Any],
) -> float:
    """Calculate the great-circle distance in km between two GPS readings.

    Uses the Haversine formula with Earth's mean radius (6371.0 km).

    Args:
        previous_reading: Earlier reading dictionary with ``latitude`` and ``longitude``.
        current_reading: Later reading dictionary with ``latitude`` and ``longitude``.

    Returns:
        Distance travelled in kilometres, rounded to 4 decimal places.
    """
    lat1, lon1 = _extract_coordinates(previous_reading, "previous_reading")
    lat2, lon2 = _extract_coordinates(current_reading, "current_reading")

    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)

    delta_lat = lat2_rad - lat1_rad
    delta_lon = lon2_rad - lon1_rad

    haversine_a = (
        math.sin(delta_lat / 2.0) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2.0) ** 2
    )
    haversine_a = min(1.0, max(0.0, haversine_a))
    central_angle = 2.0 * math.atan2(math.sqrt(haversine_a), math.sqrt(1.0 - haversine_a))
    return round(EARTH_RADIUS_KM * central_angle, 4)


def calculate_elapsed_seconds(
    previous_reading: dict[str, Any],
    current_reading: dict[str, Any],
) -> float:
    """Calculate elapsed time in seconds between two timezone-aware readings.

    Args:
        previous_reading: Earlier reading dictionary with a timezone-aware ``timestamp``.
        current_reading: Later reading dictionary with a timezone-aware ``timestamp``.

    Returns:
        Positive elapsed time in seconds, rounded to 2 decimal places.
    """
    previous_dt = _parse_aware_timestamp(previous_reading, "previous_reading")
    current_dt = _parse_aware_timestamp(current_reading, "current_reading")

    elapsed = (current_dt - previous_dt).total_seconds()
    if elapsed <= 0:
        raise ValueError(
            "current_reading timestamp must be strictly later than previous_reading timestamp."
        )
    return round(elapsed, 2)


def analyze_movement(
    previous_reading: dict[str, Any],
    current_reading: dict[str, Any],
) -> dict[str, float]:
    """Analyze vehicle movement between two consecutive GPS readings.

    Calculates distance travelled (Haversine), elapsed time, and derived
    average speed (distinct from the instantaneous GPS-reported ``speed``).

    Returns:
        Dictionary containing ``distance_km``, ``elapsed_seconds``, and
        ``average_speed_kmh``.
    """
    distance_km = calculate_distance_km(previous_reading, current_reading)
    elapsed_seconds = calculate_elapsed_seconds(previous_reading, current_reading)
    average_speed_kmh = round((distance_km / elapsed_seconds) * 3600.0, 2)

    return {
        "distance_km": distance_km,
        "elapsed_seconds": elapsed_seconds,
        "average_speed_kmh": average_speed_kmh,
    }
