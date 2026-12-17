"""Unit tests for Phase 8 Folium map and route history preparation helpers."""

import folium

from vehicle_tracking.app import (
    build_vehicle_map,
    extract_route_coordinates,
    get_map_center,
    parse_valid_map_records,
    select_latest_vehicle_location,
)
from vehicle_tracking.geofence import check_geofence, create_geofence
from vehicle_tracking.gps_simulator import (
    DEFAULT_CENTER_LATITUDE,
    DEFAULT_CENTER_LONGITUDE,
)
from vehicle_tracking.theft_detector import evaluate_vehicle_security
from vehicle_tracking.vehicle_monitor import create_vehicle_reading


def _csv_row(
    timestamp: str,
    latitude: object,
    longitude: object,
    speed: str = "35.0",
    movement_status: str = "MOVING",
    geofence_status: str = "INSIDE",
    security_status: str = "ARMED",
) -> dict[str, object]:
    """Create a deterministic CSV-style historical record dictionary."""
    return {
        "timestamp": timestamp,
        "latitude": latitude,
        "longitude": longitude,
        "speed": speed,
        "movement_status": movement_status,
        "geofence_status": geofence_status,
        "distance_from_center_km": "1.1119",
        "geofence_radius_km": "2.0",
        "security_status": security_status,
        "alert_status": "NORMAL",
        "alert_count": "0",
        "alert_types": "",
    }


def test_default_map_center_uses_pune_coordinates() -> None:
    assert get_map_center(None) == (DEFAULT_CENTER_LATITUDE, DEFAULT_CENTER_LONGITUDE)


def test_select_latest_vehicle_location_prefers_session_update_over_history() -> None:
    reading = create_vehicle_reading("2026-12-17T11:00:00+00:00", 18.5400, 73.8700, 48.0)
    gf_result = check_geofence(reading, create_geofence())
    sec_result = evaluate_vehicle_security(reading, gf_result, security_armed=True)
    latest_update = {
        "vehicle_reading": reading,
        "geofence_result": gf_result,
        "security_result": sec_result,
    }
    valid_history = parse_valid_map_records(
        [_csv_row("2026-12-17T10:00:00+00:00", "18.5204", "73.8567")]
    )

    selected = select_latest_vehicle_location(latest_update, valid_history)
    assert selected is not None
    assert selected["latitude"] == 18.5400
    assert selected["longitude"] == 73.8700
    assert get_map_center(selected) == (18.5400, 73.8700)


def test_select_latest_vehicle_location_falls_back_to_newest_valid_history() -> None:
    valid_history = parse_valid_map_records(
        [
            _csv_row("2026-12-17T10:05:00+00:00", "18.5304", "73.8600"),
            _csv_row("2026-12-17T10:00:00+00:00", "18.5204", "73.8567"),
        ]
    )
    selected = select_latest_vehicle_location(None, valid_history)
    assert selected is not None
    assert selected["timestamp"] == "2026-12-17T10:05:00+00:00"
    assert get_map_center(selected) == (18.5304, 73.8600)


def test_parse_valid_map_records_converts_coordinates_and_sorts_oldest_to_newest() -> None:
    rows = [
        _csv_row("2026-12-17T10:10:00+00:00", "18.5404", "73.8767"),
        _csv_row("2026-12-17T10:00:00+00:00", "18.5204", "73.8567"),
        _csv_row("2026-12-17T10:05:00+00:00", "18.5304", "73.8667"),
    ]

    valid = parse_valid_map_records(rows)
    assert [r["timestamp"] for r in valid] == [
        "2026-12-17T10:00:00+00:00",
        "2026-12-17T10:05:00+00:00",
        "2026-12-17T10:10:00+00:00",
    ]
    assert valid[0]["latitude"] == 18.5204
    assert valid[0]["longitude"] == 73.8567
    assert extract_route_coordinates(valid) == [
        (18.5204, 73.8567),
        (18.5304, 73.8667),
        (18.5404, 73.8767),
    ]


def test_parse_valid_map_records_ignores_malformed_rows_without_mutating_input() -> None:
    rows = [
        _csv_row("2026-12-17T10:00:00+00:00", "18.5204", "73.8567"),
        _csv_row("2026-12-17T10:01:00+00:00", "not-a-number", "73.8567"),
        _csv_row("2026-12-17T10:02:00+00:00", "95.0", "73.8567"),  # out of range
        _csv_row("2026-12-17T10:03:00+00:00", "18.5204", "185.0"),  # out of range
        _csv_row("2026-12-17T10:04:00+00:00", "nan", "73.8567"),
        _csv_row("2026-12-17T10:05:00+00:00", True, "73.8567"),
        _csv_row("bad-timestamp", "18.5250", "73.8600"),
        _csv_row("2026-12-17T10:06:00+00:00", "18.5304", "73.8667"),
    ]
    original_len = len(rows)

    valid = parse_valid_map_records(rows)
    assert len(rows) == original_len
    assert len(valid) == 2
    assert extract_route_coordinates(valid) == [
        (18.5204, 73.8567),
        (18.5304, 73.8667),
    ]


def test_parse_valid_map_records_respects_max_records_limit_keeping_latest() -> None:
    rows = [
        _csv_row(f"2026-12-17T10:0{i}:00+00:00", str(18.52 + i * 0.001), "73.8567")
        for i in range(5)
    ]

    limited = parse_valid_map_records(rows, max_records=3)
    assert len(limited) == 3
    assert [r["timestamp"] for r in limited] == [
        "2026-12-17T10:02:00+00:00",
        "2026-12-17T10:03:00+00:00",
        "2026-12-17T10:04:00+00:00",
    ]


def test_build_vehicle_map_with_empty_history() -> None:
    gf = create_geofence(18.5204, 73.8567, 2.0)
    vehicle_map, meta = build_vehicle_map(geofence=gf, history_records=[])

    assert isinstance(vehicle_map, folium.Map)
    assert meta["center"] == (18.5204, 73.8567)
    assert meta["valid_history_count"] == 0
    assert meta["route_point_count"] == 0
    assert meta["has_route"] is False
    assert meta["has_latest_location"] is False


def test_build_vehicle_map_with_one_record_has_no_route() -> None:
    gf = create_geofence(18.5204, 73.8567, 2.0)
    rows = [_csv_row("2026-12-17T10:00:00+00:00", "18.5304", "73.8667")]

    vehicle_map, meta = build_vehicle_map(geofence=gf, history_records=rows)
    assert isinstance(vehicle_map, folium.Map)
    assert meta["center"] == (18.5304, 73.8667)
    assert meta["valid_history_count"] == 1
    assert meta["route_point_count"] == 1
    assert meta["has_route"] is False
    assert meta["has_latest_location"] is True


def test_build_vehicle_map_with_multiple_records_builds_route_and_markers() -> None:
    gf = create_geofence(18.5204, 73.8567, 2.0)
    rows = [
        _csv_row("2026-12-17T10:05:00+00:00", "18.5504", "73.8767", geofence_status="OUTSIDE"),
        _csv_row("2026-12-17T10:00:00+00:00", "18.5204", "73.8567", geofence_status="INSIDE"),
        _csv_row("2026-12-17T10:02:00+00:00", "18.5304", "73.8667", geofence_status="INSIDE"),
    ]

    vehicle_map, meta = build_vehicle_map(geofence=gf, history_records=rows)
    assert isinstance(vehicle_map, folium.Map)
    assert meta["center"] == (18.5504, 73.8767)
    assert meta["valid_history_count"] == 3
    assert meta["route_point_count"] == 3
    assert meta["has_route"] is True
    assert meta["has_latest_location"] is True

    child_types = {type(child) for child in vehicle_map._children.values()}
    assert folium.Circle in child_types
    assert folium.PolyLine in child_types
    assert folium.CircleMarker in child_types
    assert folium.Marker in child_types
