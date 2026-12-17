"""Simulated GPS telemetry generator.

Generates synthetic latitude, longitude, speed, and timestamp readings around
a configurable demonstration location (defaulting to Pune, Maharashtra) so
the vehicle tracking system can be developed and tested without physical GPS
hardware.
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timezone
from typing import Any

# Default demonstration center: Pune, Maharashtra, India
DEFAULT_CENTER_LATITUDE: float = 18.5204
DEFAULT_CENTER_LONGITUDE: float = 73.8567
DEFAULT_COORDINATE_DELTA: float = 0.02  # ~2.2 km radius around the center

MIN_LATITUDE: float = -90.0
MAX_LATITUDE: float = 90.0
MIN_LONGITUDE: float = -180.0
MAX_LONGITUDE: float = 180.0

MIN_SPEED_KMH: float = 0.0
MAX_SPEED_KMH: float = 100.0


def _validate_finite_number(value: Any, name: str) -> float:
    """Ensure a value is a finite int or float (and not a bool)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a numeric value, got {type(value).__name__}.")
    numeric_value = float(value)
    if not math.isfinite(numeric_value):
        raise ValueError(f"{name} must be a finite number.")
    return numeric_value


def generate_latitude(
    center_lat: float = DEFAULT_CENTER_LATITUDE,
    delta: float = DEFAULT_COORDINATE_DELTA,
    rng: random.Random | None = None,
) -> float:
    """Generate a simulated latitude within [center_lat - delta, center_lat + delta].

    Args:
        center_lat: Center latitude in decimal degrees (default: Pune, 18.5204).
        delta: Maximum offset in degrees from center_lat (must be >= 0).
        rng: Optional ``random.Random`` instance for deterministic simulation.

    Returns:
        Simulated latitude rounded to 6 decimal places.
    """
    center = _validate_finite_number(center_lat, "center_lat")
    offset = _validate_finite_number(delta, "delta")

    if not (MIN_LATITUDE <= center <= MAX_LATITUDE):
        raise ValueError(
            f"center_lat must be between {MIN_LATITUDE} and {MAX_LATITUDE}, got {center}."
        )
    if offset < 0:
        raise ValueError(f"delta must be non-negative, got {offset}.")

    low = max(MIN_LATITUDE, center - offset)
    high = min(MAX_LATITUDE, center + offset)
    generator = rng if rng is not None else random
    return round(generator.uniform(low, high), 6)


def generate_longitude(
    center_lon: float = DEFAULT_CENTER_LONGITUDE,
    delta: float = DEFAULT_COORDINATE_DELTA,
    rng: random.Random | None = None,
) -> float:
    """Generate a simulated longitude within [center_lon - delta, center_lon + delta].

    Args:
        center_lon: Center longitude in decimal degrees (default: Pune, 73.8567).
        delta: Maximum offset in degrees from center_lon (must be >= 0).
        rng: Optional ``random.Random`` instance for deterministic simulation.

    Returns:
        Simulated longitude rounded to 6 decimal places.
    """
    center = _validate_finite_number(center_lon, "center_lon")
    offset = _validate_finite_number(delta, "delta")

    if not (MIN_LONGITUDE <= center <= MAX_LONGITUDE):
        raise ValueError(
            f"center_lon must be between {MIN_LONGITUDE} and {MAX_LONGITUDE}, got {center}."
        )
    if offset < 0:
        raise ValueError(f"delta must be non-negative, got {offset}.")

    low = max(MIN_LONGITUDE, center - offset)
    high = min(MAX_LONGITUDE, center + offset)
    generator = rng if rng is not None else random
    return round(generator.uniform(low, high), 6)


def generate_coordinates(
    center_lat: float = DEFAULT_CENTER_LATITUDE,
    center_lon: float = DEFAULT_CENTER_LONGITUDE,
    delta: float = DEFAULT_COORDINATE_DELTA,
    rng: random.Random | None = None,
) -> tuple[float, float]:
    """Generate a simulated (latitude, longitude) coordinate pair."""
    latitude = generate_latitude(center_lat=center_lat, delta=delta, rng=rng)
    longitude = generate_longitude(center_lon=center_lon, delta=delta, rng=rng)
    return latitude, longitude


def generate_speed(
    min_speed: float = MIN_SPEED_KMH,
    max_speed: float = MAX_SPEED_KMH,
    rng: random.Random | None = None,
) -> float:
    """Generate a simulated vehicle speed in km/h within [min_speed, max_speed].

    Args:
        min_speed: Minimum speed in km/h (default: 0.0).
        max_speed: Maximum speed in km/h (default: 100.0).
        rng: Optional ``random.Random`` instance for deterministic simulation.

    Returns:
        Simulated speed in km/h rounded to 2 decimal places.
    """
    low = _validate_finite_number(min_speed, "min_speed")
    high = _validate_finite_number(max_speed, "max_speed")

    if low < MIN_SPEED_KMH or high > MAX_SPEED_KMH:
        raise ValueError(
            f"Speed bounds must stay within [{MIN_SPEED_KMH}, {MAX_SPEED_KMH}] km/h."
        )
    if low > high:
        raise ValueError(f"min_speed ({low}) cannot be greater than max_speed ({high}).")

    generator = rng if rng is not None else random
    return round(generator.uniform(low, high), 2)


def generate_timestamp(dt: datetime | None = None) -> str:
    """Generate an ISO 8601 UTC timestamp string using Python's datetime module.

    Args:
        dt: Optional ``datetime`` object. If omitted, uses the current UTC time.

    Returns:
        ISO 8601 formatted timestamp string (seconds precision).
    """
    if dt is None:
        current_dt = datetime.now(timezone.utc)
    elif isinstance(dt, datetime):
        current_dt = dt
    else:
        raise TypeError(f"dt must be a datetime instance or None, got {type(dt).__name__}.")

    return current_dt.isoformat(timespec="seconds")


def generate_gps_reading(
    center_lat: float = DEFAULT_CENTER_LATITUDE,
    center_lon: float = DEFAULT_CENTER_LONGITUDE,
    delta: float = DEFAULT_COORDINATE_DELTA,
    min_speed: float = MIN_SPEED_KMH,
    max_speed: float = MAX_SPEED_KMH,
    rng: random.Random | None = None,
    dt: datetime | None = None,
) -> dict[str, Any]:
    """Generate a raw simulated GPS reading dictionary.

    Returns:
        Dictionary containing ``timestamp``, ``latitude``, ``longitude``, and ``speed``.
    """
    latitude, longitude = generate_coordinates(
        center_lat=center_lat,
        center_lon=center_lon,
        delta=delta,
        rng=rng,
    )
    speed = generate_speed(min_speed=min_speed, max_speed=max_speed, rng=rng)
    timestamp = generate_timestamp(dt=dt)

    return {
        "timestamp": timestamp,
        "latitude": latitude,
        "longitude": longitude,
        "speed": speed,
    }
