"""Unit tests for Phase 3 vehicle movement tracking functions."""

import pytest

from vehicle_tracking.vehicle_monitor import (
    STATUS_MOVING,
    STATUS_PARKED,
    analyze_movement,
    calculate_distance_km,
    calculate_elapsed_seconds,
    create_vehicle_reading,
    determine_movement_status,
)


def _sample_reading(
    timestamp: str,
    latitude: float,
    longitude: float,
    speed: float = 40.0,
) -> dict[str, object]:
    """Create a predictable five-field vehicle reading for movement tests."""
    return create_vehicle_reading(
        timestamp=timestamp,
        latitude=latitude,
        longitude=longitude,
        speed=speed,
    )


def test_calculate_distance_km_between_two_different_coordinates() -> None:
    # 0.01 degrees latitude north from Pune center is ~1.1119 km
    previous = _sample_reading("2026-12-17T10:00:00+00:00", 18.5204, 73.8567)
    current = _sample_reading("2026-12-17T10:02:00+00:00", 18.5304, 73.8567)

    distance = calculate_distance_km(previous, current)
    assert isinstance(distance, float)
    assert distance == pytest.approx(1.1119, abs=0.001)


def test_calculate_distance_km_identical_coordinates_is_zero() -> None:
    previous = _sample_reading("2026-12-17T10:00:00+00:00", 18.5204, 73.8567, speed=0.0)
    current = _sample_reading("2026-12-17T10:05:00+00:00", 18.5204, 73.8567, speed=0.0)

    assert calculate_distance_km(previous, current) == 0.0


def test_calculate_elapsed_seconds_utc_and_compatible_timezones() -> None:
    previous = _sample_reading("2026-12-17T10:00:00+00:00", 18.5204, 73.8567)
    current = _sample_reading("2026-12-17T10:02:30+00:00", 18.5304, 73.8567)
    assert calculate_elapsed_seconds(previous, current) == 150.0

    # 15:30:00+05:30 equals 10:00:00+00:00, so 10:01:00Z is 60 seconds later
    prev_ist = _sample_reading("2026-12-17T15:30:00+05:30", 18.5204, 73.8567)
    curr_z = _sample_reading("2026-12-17T10:01:00Z", 18.5304, 73.8567)
    assert calculate_elapsed_seconds(prev_ist, curr_z) == 60.0


def test_analyze_movement_returns_expected_structure_and_average_speed() -> None:
    previous = _sample_reading("2026-12-17T10:00:00+00:00", 18.5204, 73.8567, speed=30.0)
    current = _sample_reading("2026-12-17T10:02:00+00:00", 18.5304, 73.8567, speed=45.0)

    result = analyze_movement(previous, current)
    assert set(result.keys()) == {"distance_km", "elapsed_seconds", "average_speed_kmh"}
    assert result["distance_km"] == pytest.approx(1.1119, abs=0.001)
    assert result["elapsed_seconds"] == 120.0
    # 1.1119 km in 120 seconds (2 minutes) -> 33.36 km/h
    assert result["average_speed_kmh"] == pytest.approx(33.36, abs=0.05)


def test_analyze_movement_stationary_vehicle_has_zero_distance_and_speed() -> None:
    previous = _sample_reading("2026-12-17T10:00:00+00:00", 18.5204, 73.8567, speed=0.0)
    current = _sample_reading("2026-12-17T10:05:00+00:00", 18.5204, 73.8567, speed=0.0)

    result = analyze_movement(previous, current)
    assert result == {
        "distance_km": 0.0,
        "elapsed_seconds": 300.0,
        "average_speed_kmh": 0.0,
    }


@pytest.mark.parametrize(
    ("bad_lat", "bad_lon"),
    [
        (-95.0, 73.8567),
        (95.0, 73.8567),
        (18.5204, -185.0),
        (18.5204, 185.0),
        (float("nan"), 73.8567),
        (18.5204, float("inf")),
    ],
)
def test_invalid_coordinates_rejected(bad_lat: float, bad_lon: float) -> None:
    previous = {"timestamp": "2026-12-17T10:00:00+00:00", "latitude": bad_lat, "longitude": bad_lon}
    current = {"timestamp": "2026-12-17T10:01:00+00:00", "latitude": 18.5204, "longitude": 73.8567}

    with pytest.raises(ValueError):
        analyze_movement(previous, current)


@pytest.mark.parametrize("bad_value", [True, False, "18.5204", None])
def test_invalid_numeric_coordinate_types_rejected(bad_value: object) -> None:
    previous = {"timestamp": "2026-12-17T10:00:00+00:00", "latitude": bad_value, "longitude": 73.8567}
    current = {"timestamp": "2026-12-17T10:01:00+00:00", "latitude": 18.5204, "longitude": 73.8567}

    with pytest.raises(TypeError):
        analyze_movement(previous, current)


@pytest.mark.parametrize(
    "bad_timestamp",
    [
        "",
        "   ",
        "not-a-timestamp",
        "2026-12-17T10:00:00",  # naive timestamp without timezone
        None,
        123456,
    ],
)
def test_invalid_or_naive_timestamps_rejected(bad_timestamp: object) -> None:
    previous = {"timestamp": bad_timestamp, "latitude": 18.5204, "longitude": 73.8567}
    current = {"timestamp": "2026-12-17T10:01:00+00:00", "latitude": 18.5304, "longitude": 73.8567}

    with pytest.raises(ValueError):
        analyze_movement(previous, current)


def test_current_timestamp_earlier_than_previous_rejected() -> None:
    previous = _sample_reading("2026-12-17T10:05:00+00:00", 18.5204, 73.8567)
    current = _sample_reading("2026-12-17T10:00:00+00:00", 18.5304, 73.8567)

    with pytest.raises(ValueError):
        calculate_elapsed_seconds(previous, current)
    with pytest.raises(ValueError):
        analyze_movement(previous, current)


def test_identical_timestamps_rejected() -> None:
    previous = _sample_reading("2026-12-17T10:00:00+00:00", 18.5204, 73.8567)
    current = _sample_reading("2026-12-17T10:00:00+00:00", 18.5304, 73.8567)

    with pytest.raises(ValueError):
        calculate_elapsed_seconds(previous, current)
    with pytest.raises(ValueError):
        analyze_movement(previous, current)


def test_missing_required_fields_and_non_dict_inputs_rejected() -> None:
    valid = _sample_reading("2026-12-17T10:01:00+00:00", 18.5304, 73.8567)

    with pytest.raises(ValueError):
        calculate_distance_km({"latitude": 18.5204}, valid)
    with pytest.raises(ValueError):
        calculate_elapsed_seconds({"latitude": 18.5204, "longitude": 73.8567}, valid)
    with pytest.raises(TypeError):
        analyze_movement("not-a-dict", valid)  # type: ignore[arg-type]


def test_existing_parked_and_moving_functionality_unchanged() -> None:
    parked = _sample_reading("2026-12-17T10:00:00+00:00", 18.5204, 73.8567, speed=0.0)
    moving = _sample_reading("2026-12-17T10:01:00+00:00", 18.5304, 73.8567, speed=42.5)

    assert determine_movement_status(0.0) == STATUS_PARKED
    assert determine_movement_status(42.5) == STATUS_MOVING
    assert set(parked.keys()) == {
        "timestamp",
        "latitude",
        "longitude",
        "speed",
        "movement_status",
    }
    assert parked["movement_status"] == STATUS_PARKED
    assert moving["movement_status"] == STATUS_MOVING
