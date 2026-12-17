"""Unit tests for the vehicle monitor module."""

from datetime import datetime, timezone
import random

import pytest

from vehicle_tracking.vehicle_monitor import (
    STATUS_MOVING,
    STATUS_PARKED,
    create_vehicle_reading,
    determine_movement_status,
    get_simulated_vehicle_reading,
    process_gps_reading,
)


def test_determine_movement_status_parked() -> None:
    assert determine_movement_status(0) == STATUS_PARKED
    assert determine_movement_status(0.0) == STATUS_PARKED


@pytest.mark.parametrize("speed", [0.01, 1.5, 45.25, 100.0])
def test_determine_movement_status_moving(speed: float) -> None:
    assert determine_movement_status(speed) == STATUS_MOVING


def test_create_vehicle_reading_complete_structure_parked() -> None:
    reading = create_vehicle_reading(
        timestamp="2026-12-17T12:00:00+00:00",
        latitude=18.5204,
        longitude=73.8567,
        speed=0.0,
    )

    assert set(reading.keys()) == {
        "timestamp",
        "latitude",
        "longitude",
        "speed",
        "movement_status",
    }
    assert isinstance(reading["timestamp"], str)
    assert isinstance(reading["latitude"], float)
    assert isinstance(reading["longitude"], float)
    assert isinstance(reading["speed"], float)
    assert reading["movement_status"] == STATUS_PARKED


def test_create_vehicle_reading_complete_structure_moving() -> None:
    reading = create_vehicle_reading(
        timestamp="2026-12-17T12:05:00+00:00",
        latitude=18.525123,
        longitude=73.861456,
        speed=52.75,
    )

    assert reading == {
        "timestamp": "2026-12-17T12:05:00+00:00",
        "latitude": 18.525123,
        "longitude": 73.861456,
        "speed": 52.75,
        "movement_status": STATUS_MOVING,
    }


def test_process_gps_reading_adds_movement_status() -> None:
    raw = {
        "timestamp": "2026-12-17T12:10:00+00:00",
        "latitude": 18.5204,
        "longitude": 73.8567,
        "speed": 34.5,
    }
    processed = process_gps_reading(raw)
    assert processed["movement_status"] == STATUS_MOVING
    assert processed["speed"] == 34.5


def test_get_simulated_vehicle_reading_deterministic() -> None:
    fixed_dt = datetime(2026, 12, 17, 12, 15, 0, tzinfo=timezone.utc)
    reading = get_simulated_vehicle_reading(rng=random.Random(10), dt=fixed_dt)

    assert set(reading.keys()) == {
        "timestamp",
        "latitude",
        "longitude",
        "speed",
        "movement_status",
    }
    assert reading["timestamp"] == "2026-12-17T12:15:00+00:00"
    assert reading["movement_status"] in {STATUS_PARKED, STATUS_MOVING}


@pytest.mark.parametrize("bad_speed", [-0.1, -50.0, 100.1, float("nan"), float("inf")])
def test_invalid_speed_values_raise_value_error(bad_speed: float) -> None:
    with pytest.raises(ValueError):
        determine_movement_status(bad_speed)


@pytest.mark.parametrize("bad_speed", ["40", None, True, False])
def test_invalid_speed_types_raise_type_error(bad_speed: object) -> None:
    with pytest.raises(TypeError):
        determine_movement_status(bad_speed)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("lat", "lon"),
    [
        (-91.0, 73.8567),
        (91.0, 73.8567),
        (18.5204, -181.0),
        (18.5204, 181.0),
        (float("nan"), 73.8567),
        (18.5204, float("inf")),
    ],
)
def test_invalid_coordinates_raise_value_error(lat: float, lon: float) -> None:
    with pytest.raises(ValueError):
        create_vehicle_reading(
            timestamp="2026-12-17T12:00:00+00:00",
            latitude=lat,
            longitude=lon,
            speed=20.0,
        )


@pytest.mark.parametrize("bad_timestamp", ["", "   ", "not-a-timestamp", None, 12345])
def test_invalid_timestamp_raises_value_error(bad_timestamp: object) -> None:
    with pytest.raises(ValueError):
        create_vehicle_reading(
            timestamp=bad_timestamp,  # type: ignore[arg-type]
            latitude=18.5204,
            longitude=73.8567,
            speed=10.0,
        )


def test_process_gps_reading_rejects_non_dict_and_missing_fields() -> None:
    with pytest.raises(TypeError):
        process_gps_reading(["not", "a", "dict"])  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        process_gps_reading({"timestamp": "2026-12-17T12:00:00+00:00", "latitude": 18.52})
