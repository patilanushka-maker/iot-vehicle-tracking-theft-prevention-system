"""Rule-based simulated theft detection module.

Evaluates a vehicle's movement status, geofence status, and a configurable
security mode (armed or disarmed) to flag suspicious simulated situations.

Important:
    All alerts are generated locally by this Python simulation to indicate
    suspicious activity rather than confirmed vehicle theft. No SMS, email,
    push notification, real security hardware, or vehicle immobilization is
    connected.
"""

from __future__ import annotations

from typing import Any

from vehicle_tracking.geofence import GEOFENCE_INSIDE, GEOFENCE_OUTSIDE
from vehicle_tracking.vehicle_monitor import (
    STATUS_MOVING,
    STATUS_PARKED,
    validate_coordinates,
    validate_speed,
    validate_timestamp,
)

SECURITY_ARMED: str = "ARMED"
SECURITY_DISARMED: str = "DISARMED"

ALERT_STATUS_NORMAL: str = "NORMAL"
ALERT_STATUS_ALERT: str = "ALERT"

ALERT_UNEXPECTED_MOVEMENT: str = "UNEXPECTED_MOVEMENT"
ALERT_GEOFENCE_EXIT: str = "GEOFENCE_EXIT"

MSG_UNEXPECTED_MOVEMENT: str = "Vehicle movement detected while security is armed."
MSG_GEOFENCE_EXIT: str = "Vehicle is outside the configured geofence."

REQUIRED_VEHICLE_READING_FIELDS: tuple[str, ...] = (
    "timestamp",
    "latitude",
    "longitude",
    "speed",
    "movement_status",
)

VALID_MOVEMENT_STATUSES: frozenset[str] = frozenset({STATUS_PARKED, STATUS_MOVING})
VALID_GEOFENCE_STATUSES: frozenset[str] = frozenset({GEOFENCE_INSIDE, GEOFENCE_OUTSIDE})


def create_alert(alert_type: str, message: str, timestamp: str) -> dict[str, str]:
    """Create a structured simulated security alert dictionary."""
    valid_timestamp = validate_timestamp(timestamp)
    return {
        "alert_type": alert_type,
        "message": message,
        "timestamp": valid_timestamp,
    }


def _validate_security_armed(security_armed: Any) -> bool:
    """Ensure security_armed is a strict Python bool (not int/str/None)."""
    if not isinstance(security_armed, bool):
        raise TypeError(
            f"security_armed must be a boolean (True or False), got {type(security_armed).__name__}."
        )
    return security_armed


def _validate_vehicle_reading(vehicle_reading: Any) -> tuple[str, str]:
    """Validate a five-field vehicle reading and return (timestamp, movement_status)."""
    if not isinstance(vehicle_reading, dict):
        raise TypeError(
            f"vehicle_reading must be a dictionary, got {type(vehicle_reading).__name__}."
        )

    missing = [
        field for field in REQUIRED_VEHICLE_READING_FIELDS if field not in vehicle_reading
    ]
    if missing:
        raise ValueError(
            f"vehicle_reading is missing required fields: {', '.join(missing)}."
        )

    valid_timestamp = validate_timestamp(vehicle_reading["timestamp"])
    validate_coordinates(vehicle_reading["latitude"], vehicle_reading["longitude"])
    validate_speed(vehicle_reading["speed"])

    movement_status = vehicle_reading["movement_status"]
    if not isinstance(movement_status, str) or movement_status not in VALID_MOVEMENT_STATUSES:
        raise ValueError(
            f"movement_status must be one of {sorted(VALID_MOVEMENT_STATUSES)}, "
            f"got {movement_status!r}."
        )

    return valid_timestamp, movement_status


def _validate_geofence_result(geofence_result: Any) -> str:
    """Validate a geofence evaluation result and return geofence_status."""
    if not isinstance(geofence_result, dict):
        raise TypeError(
            f"geofence_result must be a dictionary, got {type(geofence_result).__name__}."
        )

    if "geofence_status" not in geofence_result:
        raise ValueError("geofence_result is missing required field: geofence_status.")

    geofence_status = geofence_result["geofence_status"]
    if not isinstance(geofence_status, str) or geofence_status not in VALID_GEOFENCE_STATUSES:
        raise ValueError(
            f"geofence_status must be one of {sorted(VALID_GEOFENCE_STATUSES)}, "
            f"got {geofence_status!r}."
        )

    return geofence_status


def evaluate_vehicle_security(
    vehicle_reading: dict[str, Any],
    geofence_result: dict[str, Any],
    security_armed: bool = True,
) -> dict[str, Any]:
    """Evaluate vehicle security using rule-based checks.

    Rules:
        1. If ``security_armed`` is ``True`` and ``movement_status`` is ``MOVING``,
           add an ``UNEXPECTED_MOVEMENT`` alert.
        2. If ``geofence_status`` is ``OUTSIDE``, add a ``GEOFENCE_EXIT`` alert
           (regardless of whether security is armed or disarmed).
        3. If neither condition applies, return ``NORMAL`` with no alerts.

    Args:
        vehicle_reading: Validated 5-field vehicle reading dictionary.
        geofence_result: Result dictionary returned by ``check_geofence()``.
        security_armed: Strict boolean indicating whether security is armed.

    Returns:
        Dictionary containing ``security_status``, ``alert_status``,
        ``alert_count``, and ``alerts``.
    """
    is_armed = _validate_security_armed(security_armed)
    timestamp, movement_status = _validate_vehicle_reading(vehicle_reading)
    geofence_status = _validate_geofence_result(geofence_result)

    alerts: list[dict[str, str]] = []

    if is_armed and movement_status == STATUS_MOVING:
        alerts.append(
            create_alert(
                alert_type=ALERT_UNEXPECTED_MOVEMENT,
                message=MSG_UNEXPECTED_MOVEMENT,
                timestamp=timestamp,
            )
        )

    if geofence_status == GEOFENCE_OUTSIDE:
        alerts.append(
            create_alert(
                alert_type=ALERT_GEOFENCE_EXIT,
                message=MSG_GEOFENCE_EXIT,
                timestamp=timestamp,
            )
        )

    alert_count = len(alerts)
    return {
        "security_status": SECURITY_ARMED if is_armed else SECURITY_DISARMED,
        "alert_status": ALERT_STATUS_ALERT if alert_count > 0 else ALERT_STATUS_NORMAL,
        "alert_count": alert_count,
        "alerts": alerts,
    }
