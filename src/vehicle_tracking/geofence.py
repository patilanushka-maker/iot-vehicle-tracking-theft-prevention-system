"""Circular geofencing module for the vehicle tracking simulation.

A geofence is a virtual geographical boundary. This module defines a circular
safe zone around a center coordinate (defaulting to Pune, Maharashtra with a
2.0 km radius) and checks whether a simulated vehicle reading is INSIDE or
OUTSIDE that boundary using the Haversine distance formula.
"""

from __future__ import annotations

import math
from typing import Any

from vehicle_tracking.gps_simulator import (
    DEFAULT_CENTER_LATITUDE,
    DEFAULT_CENTER_LONGITUDE,
)
from vehicle_tracking.vehicle_monitor import (
    calculate_distance_km,
    validate_coordinates,
)

GEOFENCE_INSIDE: str = "INSIDE"
GEOFENCE_OUTSIDE: str = "OUTSIDE"

DEFAULT_GEOFENCE_RADIUS_KM: float = 2.0

REQUIRED_GEOFENCE_FIELDS: tuple[str, ...] = (
    "center_latitude",
    "center_longitude",
    "radius_km",
)


def _validate_radius_km(radius_km: Any) -> float:
    """Validate that the geofence radius is a positive finite number."""
    if isinstance(radius_km, bool) or not isinstance(radius_km, (int, float)):
        raise TypeError(
            f"radius_km must be a numeric value, got {type(radius_km).__name__}."
        )
    numeric_radius = float(radius_km)
    if not math.isfinite(numeric_radius):
        raise ValueError("radius_km must be a finite number.")
    if numeric_radius <= 0.0:
        raise ValueError(f"radius_km must be greater than 0, got {numeric_radius}.")
    return round(numeric_radius, 4)


def create_geofence(
    center_latitude: float = DEFAULT_CENTER_LATITUDE,
    center_longitude: float = DEFAULT_CENTER_LONGITUDE,
    radius_km: float = DEFAULT_GEOFENCE_RADIUS_KM,
) -> dict[str, float]:
    """Create and validate a circular geofence configuration.

    Args:
        center_latitude: Center latitude in decimal degrees (default: Pune, 18.5204).
        center_longitude: Center longitude in decimal degrees (default: Pune, 73.8567).
        radius_km: Positive radius of the safe zone in kilometres (default: 2.0 km).

    Returns:
        Dictionary containing ``center_latitude``, ``center_longitude``, and ``radius_km``.
    """
    valid_lat, valid_lon = validate_coordinates(center_latitude, center_longitude)
    valid_radius = _validate_radius_km(radius_km)

    return {
        "center_latitude": valid_lat,
        "center_longitude": valid_lon,
        "radius_km": valid_radius,
    }


def _validate_geofence_config(geofence: Any) -> tuple[float, float, float]:
    """Validate a geofence configuration dictionary and return (lat, lon, radius_km)."""
    if not isinstance(geofence, dict):
        raise TypeError(
            f"geofence must be a dictionary, got {type(geofence).__name__}."
        )
    missing = [field for field in REQUIRED_GEOFENCE_FIELDS if field not in geofence]
    if missing:
        raise ValueError(
            f"geofence is missing required fields: {', '.join(missing)}."
        )

    center_lat, center_lon = validate_coordinates(
        geofence["center_latitude"],
        geofence["center_longitude"],
    )
    radius_km = _validate_radius_km(geofence["radius_km"])
    return center_lat, center_lon, radius_km


def check_geofence(
    vehicle_reading: dict[str, Any],
    geofence: dict[str, Any],
) -> dict[str, Any]:
    """Check whether a vehicle reading is INSIDE or OUTSIDE a circular geofence.

    Reuses the Haversine distance calculation from ``vehicle_monitor``. A
    vehicle at a distance less than or equal to ``radius_km`` is ``INSIDE``;
    a distance strictly greater than ``radius_km`` is ``OUTSIDE``.

    Args:
        vehicle_reading: Vehicle reading dictionary containing ``latitude`` and ``longitude``.
        geofence: Geofence dictionary created by ``create_geofence``.

    Returns:
        Dictionary containing ``geofence_status``, ``distance_from_center_km``,
        and ``geofence_radius_km``.
    """
    if not isinstance(vehicle_reading, dict):
        raise TypeError(
            f"vehicle_reading must be a dictionary, got {type(vehicle_reading).__name__}."
        )
    missing_reading_fields = [
        field for field in ("latitude", "longitude") if field not in vehicle_reading
    ]
    if missing_reading_fields:
        raise ValueError(
            "vehicle_reading is missing required fields: "
            f"{', '.join(missing_reading_fields)}."
        )

    validate_coordinates(vehicle_reading["latitude"], vehicle_reading["longitude"])
    center_lat, center_lon, radius_km = _validate_geofence_config(geofence)

    center_point = {
        "latitude": center_lat,
        "longitude": center_lon,
    }
    distance_km = calculate_distance_km(center_point, vehicle_reading)
    status = GEOFENCE_INSIDE if distance_km <= radius_km else GEOFENCE_OUTSIDE

    return {
        "geofence_status": status,
        "distance_from_center_km": distance_km,
        "geofence_radius_km": radius_km,
    }
