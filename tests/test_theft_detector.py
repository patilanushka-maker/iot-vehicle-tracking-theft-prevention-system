"""Unit tests for Phase 5 rule-based theft detection module."""

import pytest

from vehicle_tracking.geofence import (
    GEOFENCE_INSIDE,
    GEOFENCE_OUTSIDE,
    check_geofence,
    create_geofence,
)
from vehicle_tracking.theft_detector import (
    ALERT_GEOFENCE_EXIT,
    ALERT_STATUS_ALERT,
    ALERT_STATUS_NORMAL,
    ALERT_UNEXPECTED_MOVEMENT,
    MSG_GEOFENCE_EXIT,
    MSG_UNEXPECTED_MOVEMENT,
    SECURITY_ARMED,
    SECURITY_DISARMED,
    evaluate_vehicle_security,
)
from vehicle_tracking.vehicle_monitor import (
    STATUS_MOVING,
    STATUS_PARKED,
    analyze_movement,
    create_vehicle_reading,
)

SAMPLE_TIMESTAMP = "2026-12-17T10:30:00+00:00"
DEFAULT_GEOFENCE = create_geofence(18.5204, 73.8567, 2.0)


def _reading(lat: float, lon: float, speed: float, timestamp: str = SAMPLE_TIMESTAMP) -> dict[str, object]:
    """Create a deterministic five-field vehicle reading."""
    return create_vehicle_reading(
        timestamp=timestamp,
        latitude=lat,
        longitude=lon,
        speed=speed,
    )


def test_armed_parked_inside_returns_normal() -> None:
    reading = _reading(18.5204, 73.8567, speed=0.0)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    result = evaluate_vehicle_security(reading, gf_result, security_armed=True)
    assert result == {
        "security_status": SECURITY_ARMED,
        "alert_status": ALERT_STATUS_NORMAL,
        "alert_count": 0,
        "alerts": [],
    }


def test_armed_moving_inside_returns_unexpected_movement() -> None:
    reading = _reading(18.5304, 73.8567, speed=35.0)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)
    assert gf_result["geofence_status"] == GEOFENCE_INSIDE

    result = evaluate_vehicle_security(reading, gf_result, security_armed=True)
    assert result == {
        "security_status": SECURITY_ARMED,
        "alert_status": ALERT_STATUS_ALERT,
        "alert_count": 1,
        "alerts": [
            {
                "alert_type": ALERT_UNEXPECTED_MOVEMENT,
                "message": MSG_UNEXPECTED_MOVEMENT,
                "timestamp": SAMPLE_TIMESTAMP,
            }
        ],
    }


def test_armed_parked_outside_returns_geofence_exit() -> None:
    reading = _reading(18.5504, 73.8567, speed=0.0)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)
    assert gf_result["geofence_status"] == GEOFENCE_OUTSIDE

    result = evaluate_vehicle_security(reading, gf_result, security_armed=True)
    assert result == {
        "security_status": SECURITY_ARMED,
        "alert_status": ALERT_STATUS_ALERT,
        "alert_count": 1,
        "alerts": [
            {
                "alert_type": ALERT_GEOFENCE_EXIT,
                "message": MSG_GEOFENCE_EXIT,
                "timestamp": SAMPLE_TIMESTAMP,
            }
        ],
    }


def test_armed_moving_outside_returns_both_alerts() -> None:
    reading = _reading(18.5504, 73.8567, speed=58.5)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    result = evaluate_vehicle_security(reading, gf_result, security_armed=True)
    assert result["security_status"] == SECURITY_ARMED
    assert result["alert_status"] == ALERT_STATUS_ALERT
    assert result["alert_count"] == 2
    assert result["alerts"] == [
        {
            "alert_type": ALERT_UNEXPECTED_MOVEMENT,
            "message": MSG_UNEXPECTED_MOVEMENT,
            "timestamp": SAMPLE_TIMESTAMP,
        },
        {
            "alert_type": ALERT_GEOFENCE_EXIT,
            "message": MSG_GEOFENCE_EXIT,
            "timestamp": SAMPLE_TIMESTAMP,
        },
    ]


def test_disarmed_moving_inside_returns_normal() -> None:
    reading = _reading(18.5304, 73.8567, speed=42.0)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    result = evaluate_vehicle_security(reading, gf_result, security_armed=False)
    assert result == {
        "security_status": SECURITY_DISARMED,
        "alert_status": ALERT_STATUS_NORMAL,
        "alert_count": 0,
        "alerts": [],
    }


def test_disarmed_parked_outside_returns_geofence_exit() -> None:
    reading = _reading(18.5504, 73.8567, speed=0.0)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    result = evaluate_vehicle_security(reading, gf_result, security_armed=False)
    assert result == {
        "security_status": SECURITY_DISARMED,
        "alert_status": ALERT_STATUS_ALERT,
        "alert_count": 1,
        "alerts": [
            {
                "alert_type": ALERT_GEOFENCE_EXIT,
                "message": MSG_GEOFENCE_EXIT,
                "timestamp": SAMPLE_TIMESTAMP,
            }
        ],
    }


def test_disarmed_moving_outside_returns_only_geofence_exit() -> None:
    reading = _reading(18.5504, 73.8567, speed=60.0)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    result = evaluate_vehicle_security(reading, gf_result, security_armed=False)
    assert result["security_status"] == SECURITY_DISARMED
    assert result["alert_status"] == ALERT_STATUS_ALERT
    assert result["alert_count"] == 1
    assert result["alerts"][0]["alert_type"] == ALERT_GEOFENCE_EXIT
    assert result["alerts"][0]["timestamp"] == SAMPLE_TIMESTAMP


@pytest.mark.parametrize("bad_mode", [1, 0, "True", "False", "ARMED", None, [], {}])
def test_invalid_security_mode_raises_type_error(bad_mode: object) -> None:
    reading = _reading(18.5204, 73.8567, speed=0.0)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    with pytest.raises(TypeError):
        evaluate_vehicle_security(reading, gf_result, security_armed=bad_mode)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_status", ["IDLE", "STOPPED", "", None, 123, True])
def test_invalid_movement_status_raises_value_error(bad_status: object) -> None:
    reading = _reading(18.5204, 73.8567, speed=0.0)
    reading["movement_status"] = bad_status
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    with pytest.raises(ValueError):
        evaluate_vehicle_security(reading, gf_result, security_armed=True)


@pytest.mark.parametrize("bad_gf_status", ["NEAR", "BORDER", "", None, 0, False])
def test_invalid_geofence_status_raises_value_error(bad_gf_status: object) -> None:
    reading = _reading(18.5204, 73.8567, speed=0.0)
    gf_result = {
        "geofence_status": bad_gf_status,
        "distance_from_center_km": 0.0,
        "geofence_radius_km": 2.0,
    }

    with pytest.raises(ValueError):
        evaluate_vehicle_security(reading, gf_result, security_armed=True)


def test_missing_required_fields_and_non_dict_inputs_rejected() -> None:
    reading = _reading(18.5204, 73.8567, speed=0.0)
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    with pytest.raises(TypeError):
        evaluate_vehicle_security("not-a-dict", gf_result)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        evaluate_vehicle_security(reading, "not-a-dict")  # type: ignore[arg-type]

    incomplete_reading = {k: v for k, v in reading.items() if k != "movement_status"}
    with pytest.raises(ValueError):
        evaluate_vehicle_security(incomplete_reading, gf_result)

    with pytest.raises(ValueError):
        evaluate_vehicle_security(reading, {"distance_from_center_km": 0.0})


@pytest.mark.parametrize("bad_timestamp", ["", "   ", "not-a-timestamp", None, 12345])
def test_invalid_timestamp_rejected(bad_timestamp: object) -> None:
    reading = _reading(18.5204, 73.8567, speed=0.0)
    reading["timestamp"] = bad_timestamp
    gf_result = check_geofence(reading, DEFAULT_GEOFENCE)

    with pytest.raises(ValueError):
        evaluate_vehicle_security(reading, gf_result, security_armed=True)


def test_existing_gps_movement_and_geofence_unchanged() -> None:
    r1 = _reading(18.5204, 73.8567, speed=0.0, timestamp="2026-12-17T10:00:00+00:00")
    r2 = _reading(18.5304, 73.8567, speed=35.0, timestamp="2026-12-17T10:02:00+00:00")

    assert r1["movement_status"] == STATUS_PARKED
    assert r2["movement_status"] == STATUS_MOVING

    movement = analyze_movement(r1, r2)
    assert movement["distance_km"] == pytest.approx(1.1119, abs=0.001)
    assert movement["elapsed_seconds"] == 120.0

    gf_result = check_geofence(r2, DEFAULT_GEOFENCE)
    assert gf_result["geofence_status"] == GEOFENCE_INSIDE
