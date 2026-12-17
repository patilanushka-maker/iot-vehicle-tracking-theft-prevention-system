"""Unit tests for Phase 4 circular geofencing module."""

import pytest

from vehicle_tracking.geofence import (
    DEFAULT_GEOFENCE_RADIUS_KM,
    GEOFENCE_INSIDE,
    GEOFENCE_OUTSIDE,
    check_geofence,
    create_geofence,
)
from vehicle_tracking.gps_simulator import (
    DEFAULT_CENTER_LATITUDE,
    DEFAULT_CENTER_LONGITUDE,
)
from vehicle_tracking.vehicle_monitor import (
    STATUS_MOVING,
    analyze_movement,
    calculate_distance_km,
    create_vehicle_reading,
)


def _reading(lat: float, lon: float, timestamp: str = "2026-12-17T10:00:00+00:00") -> dict[str, object]:
    """Create a deterministic five-field vehicle reading."""
    return create_vehicle_reading(
        timestamp=timestamp,
        latitude=lat,
        longitude=lon,
        speed=35.0,
    )


def test_create_geofence_defaults_to_pune_with_2km_radius() -> None:
    gf = create_geofence()
    assert gf == {
        "center_latitude": DEFAULT_CENTER_LATITUDE,
        "center_longitude": DEFAULT_CENTER_LONGITUDE,
        "radius_km": DEFAULT_GEOFENCE_RADIUS_KM,
    }


def test_vehicle_at_geofence_center_is_inside_with_zero_distance() -> None:
    gf = create_geofence(18.5204, 73.8567, 2.0)
    reading = _reading(18.5204, 73.8567)

    result = check_geofence(reading, gf)
    assert result == {
        "geofence_status": GEOFENCE_INSIDE,
        "distance_from_center_km": 0.0,
        "geofence_radius_km": 2.0,
    }


def test_vehicle_inside_geofence_boundary() -> None:
    # 0.01 degrees north is ~1.1119 km from center, inside a 2.0 km radius
    gf = create_geofence(18.5204, 73.8567, 2.0)
    reading = _reading(18.5304, 73.8567)

    result = check_geofence(reading, gf)
    assert set(result.keys()) == {
        "geofence_status",
        "distance_from_center_km",
        "geofence_radius_km",
    }
    assert result["geofence_status"] == GEOFENCE_INSIDE
    assert result["distance_from_center_km"] == pytest.approx(1.1119, abs=0.001)
    assert result["geofence_radius_km"] == 2.0


def test_vehicle_outside_geofence_boundary() -> None:
    # 0.03 degrees north is ~3.3358 km from center, outside a 2.0 km radius
    gf = create_geofence(18.5204, 73.8567, 2.0)
    reading = _reading(18.5504, 73.8567)

    result = check_geofence(reading, gf)
    assert result["geofence_status"] == GEOFENCE_OUTSIDE
    assert result["distance_from_center_km"] == pytest.approx(3.3358, abs=0.001)
    assert result["geofence_radius_km"] == 2.0


def test_vehicle_exactly_on_boundary_is_inside() -> None:
    # Exact distance for 0.01 degrees north is 1.1119 km
    center_point = {"latitude": 18.5204, "longitude": 73.8567}
    boundary_reading = _reading(18.5304, 73.8567)
    exact_distance = calculate_distance_km(center_point, boundary_reading)

    gf = create_geofence(18.5204, 73.8567, exact_distance)
    result = check_geofence(boundary_reading, gf)

    assert result["distance_from_center_km"] == exact_distance
    assert result["geofence_radius_km"] == exact_distance
    assert result["geofence_status"] == GEOFENCE_INSIDE


@pytest.mark.parametrize(
    ("bad_lat", "bad_lon"),
    [
        (-90.1, 73.8567),
        (90.1, 73.8567),
        (18.5204, -180.1),
        (18.5204, 180.1),
        (float("nan"), 73.8567),
        (18.5204, float("inf")),
    ],
)
def test_create_geofence_rejects_invalid_coordinates(bad_lat: float, bad_lon: float) -> None:
    with pytest.raises(ValueError):
        create_geofence(bad_lat, bad_lon, 2.0)


@pytest.mark.parametrize("bad_radius", [0, 0.0, -0.5, -10.0, float("nan"), float("inf"), float("-inf")])
def test_create_geofence_rejects_non_positive_or_non_finite_radius(bad_radius: float) -> None:
    with pytest.raises(ValueError):
        create_geofence(18.5204, 73.8567, bad_radius)


@pytest.mark.parametrize("bad_value", [True, False, "2.0", None])
def test_create_geofence_rejects_boolean_string_none_numeric_inputs(bad_value: object) -> None:
    with pytest.raises(TypeError):
        create_geofence(bad_value, 73.8567, 2.0)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        create_geofence(18.5204, bad_value, 2.0)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        create_geofence(18.5204, 73.8567, bad_value)  # type: ignore[arg-type]


def test_check_geofence_rejects_missing_vehicle_reading_fields_and_bad_types() -> None:
    gf = create_geofence()

    with pytest.raises(TypeError):
        check_geofence("not-a-dict", gf)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        check_geofence({"latitude": 18.5204}, gf)
    with pytest.raises(ValueError):
        check_geofence({"longitude": 73.8567}, gf)
    with pytest.raises(TypeError):
        check_geofence({"latitude": True, "longitude": 73.8567}, gf)


def test_check_geofence_rejects_invalid_geofence_configuration() -> None:
    reading = _reading(18.5204, 73.8567)

    with pytest.raises(TypeError):
        check_geofence(reading, "not-a-dict")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        check_geofence(reading, {"center_latitude": 18.5204, "center_longitude": 73.8567})
    with pytest.raises(ValueError):
        check_geofence(
            reading,
            {"center_latitude": 18.5204, "center_longitude": 73.8567, "radius_km": -1.0},
        )
    with pytest.raises(TypeError):
        check_geofence(
            reading,
            {"center_latitude": 18.5204, "center_longitude": 73.8567, "radius_km": True},
        )


def test_existing_gps_and_movement_tracking_unchanged() -> None:
    r1 = _reading(18.5204, 73.8567, timestamp="2026-12-17T10:00:00+00:00")
    r2 = _reading(18.5304, 73.8567, timestamp="2026-12-17T10:02:00+00:00")

    assert set(r1.keys()) == {
        "timestamp",
        "latitude",
        "longitude",
        "speed",
        "movement_status",
    }
    assert r1["movement_status"] == STATUS_MOVING

    movement = analyze_movement(r1, r2)
    assert movement["distance_km"] == pytest.approx(1.1119, abs=0.001)
    assert movement["elapsed_seconds"] == 120.0
    assert movement["average_speed_kmh"] == pytest.approx(33.36, abs=0.05)
