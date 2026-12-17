"""Unit tests for the simulated GPS telemetry generator."""

from datetime import datetime, timezone
import random

import pytest

from vehicle_tracking.gps_simulator import (
    DEFAULT_CENTER_LATITUDE,
    DEFAULT_CENTER_LONGITUDE,
    DEFAULT_COORDINATE_DELTA,
    MAX_SPEED_KMH,
    MIN_SPEED_KMH,
    generate_coordinates,
    generate_gps_reading,
    generate_latitude,
    generate_longitude,
    generate_speed,
    generate_timestamp,
)


def test_generate_latitude_within_default_pune_bounds() -> None:
    rng = random.Random(42)
    for _ in range(50):
        lat = generate_latitude(rng=rng)
        assert isinstance(lat, float)
        assert (
            DEFAULT_CENTER_LATITUDE - DEFAULT_COORDINATE_DELTA
            <= lat
            <= DEFAULT_CENTER_LATITUDE + DEFAULT_COORDINATE_DELTA
        )


def test_generate_longitude_within_default_pune_bounds() -> None:
    rng = random.Random(42)
    for _ in range(50):
        lon = generate_longitude(rng=rng)
        assert isinstance(lon, float)
        assert (
            DEFAULT_CENTER_LONGITUDE - DEFAULT_COORDINATE_DELTA
            <= lon
            <= DEFAULT_CENTER_LONGITUDE + DEFAULT_COORDINATE_DELTA
        )


def test_generate_coordinates_respects_custom_area_and_zero_delta() -> None:
    lat, lon = generate_coordinates(center_lat=18.55, center_lon=73.90, delta=0.0)
    assert lat == 18.55
    assert lon == 73.90


def test_coordinate_boundaries_clamp_to_valid_earth_limits() -> None:
    rng = random.Random(7)
    lat = generate_latitude(center_lat=89.99, delta=1.0, rng=rng)
    lon = generate_longitude(center_lon=-179.99, delta=1.0, rng=rng)
    assert -90.0 <= lat <= 90.0
    assert -180.0 <= lon <= 180.0


@pytest.mark.parametrize("bad_lat", [-90.1, 90.1, float("nan"), float("inf")])
def test_generate_latitude_rejects_out_of_range_or_non_finite(bad_lat: float) -> None:
    with pytest.raises(ValueError):
        generate_latitude(center_lat=bad_lat)


@pytest.mark.parametrize("bad_lon", [-180.1, 180.1, float("nan"), float("-inf")])
def test_generate_longitude_rejects_out_of_range_or_non_finite(bad_lon: float) -> None:
    with pytest.raises(ValueError):
        generate_longitude(center_lon=bad_lon)


def test_generate_coordinates_rejects_negative_delta() -> None:
    with pytest.raises(ValueError):
        generate_latitude(delta=-0.01)
    with pytest.raises(ValueError):
        generate_longitude(delta=-0.01)


def test_generate_speed_within_default_bounds() -> None:
    rng = random.Random(123)
    for _ in range(50):
        speed = generate_speed(rng=rng)
        assert isinstance(speed, float)
        assert MIN_SPEED_KMH <= speed <= MAX_SPEED_KMH


def test_generate_speed_supports_exact_bounds() -> None:
    assert generate_speed(min_speed=0.0, max_speed=0.0) == 0.0
    assert generate_speed(min_speed=60.0, max_speed=60.0) == 60.0


@pytest.mark.parametrize(
    ("min_s", "max_s"),
    [
        (-1.0, 50.0),
        (0.0, 120.0),
        (70.0, 40.0),
    ],
)
def test_generate_speed_rejects_invalid_bounds(min_s: float, max_s: float) -> None:
    with pytest.raises(ValueError):
        generate_speed(min_speed=min_s, max_speed=max_s)


def test_generate_timestamp_default_is_valid_iso_string() -> None:
    ts = generate_timestamp()
    assert isinstance(ts, str)
    parsed = datetime.fromisoformat(ts)
    assert parsed.tzinfo is not None


def test_generate_timestamp_deterministic_with_explicit_datetime() -> None:
    fixed_dt = datetime(2026, 12, 17, 12, 30, 45, tzinfo=timezone.utc)
    assert generate_timestamp(dt=fixed_dt) == "2026-12-17T12:30:45+00:00"


def test_generate_timestamp_rejects_non_datetime() -> None:
    with pytest.raises(TypeError):
        generate_timestamp(dt="2026-12-17T12:30:45+00:00")  # type: ignore[arg-type]


def test_generate_gps_reading_deterministic_output() -> None:
    fixed_dt = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)
    reading_a = generate_gps_reading(rng=random.Random(99), dt=fixed_dt)
    reading_b = generate_gps_reading(rng=random.Random(99), dt=fixed_dt)

    assert reading_a == reading_b
    assert set(reading_a.keys()) == {"timestamp", "latitude", "longitude", "speed"}
    assert reading_a["timestamp"] == "2026-12-17T12:00:00+00:00"
