"""Streamlit dashboard for the IoT-Based Vehicle Tracking & Theft Prevention System.

Provides an interactive local interface to generate simulated GPS updates,
evaluate circular geofencing and rule-based security alerts, visualize the
simulated vehicle location, geofence boundary, and route history on a Folium
map, save records to local CSV storage, and inspect tracking history.

Important:
    This is a Python-based software simulation. GPS readings, map markers,
    routes, and security alerts are simulated locally; no physical vehicle,
    GPS hardware, ignition control, or external notification service is
    connected.

Launch from the project root:
    streamlit run src/vehicle_tracking/app.py
"""

from __future__ import annotations

import html
import math
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

# Ensure the src/ directory is importable when launched via `streamlit run src/vehicle_tracking/app.py`
SRC_DIR: Path = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from vehicle_tracking.data_manager import (  # noqa: E402
    CSV_COLUMNS,
    export_tracking_history_csv,
    load_tracking_history,
    save_tracking_record,
)
from vehicle_tracking.geofence import (  # noqa: E402
    DEFAULT_GEOFENCE_RADIUS_KM,
    GEOFENCE_OUTSIDE,
    check_geofence,
    create_geofence,
)
from vehicle_tracking.gps_simulator import (  # noqa: E402
    DEFAULT_CENTER_LATITUDE,
    DEFAULT_CENTER_LONGITUDE,
    MAX_LATITUDE,
    MAX_LONGITUDE,
    MIN_LATITUDE,
    MIN_LONGITUDE,
    generate_gps_reading,
)
from vehicle_tracking.theft_detector import (  # noqa: E402
    SECURITY_ARMED,
    SECURITY_DISARMED,
    evaluate_vehicle_security,
)
from vehicle_tracking.vehicle_monitor import process_gps_reading  # noqa: E402

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
HISTORY_FILE_PATH: Path = PROJECT_ROOT / "data" / "vehicle_tracking_history.csv"

DOWNLOAD_FILENAME: str = "vehicle_tracking_history.csv"
DOWNLOAD_MIME_TYPE: str = "text/csv"

MAX_MAP_HISTORY_RECORDS: int = 500

NUMERIC_HISTORY_COLUMNS: tuple[str, ...] = (
    "latitude",
    "longitude",
    "speed",
    "distance_from_center_km",
    "geofence_radius_km",
    "alert_count",
)


def build_tracking_record(
    vehicle_reading: dict[str, Any],
    geofence_result: dict[str, Any],
    security_result: dict[str, Any],
) -> dict[str, Any]:
    """Combine vehicle, geofence, and security outputs into a 12-field CSV record."""
    alerts = security_result.get("alerts", [])
    alert_types = ", ".join(alert["alert_type"] for alert in alerts)

    return {
        "timestamp": vehicle_reading["timestamp"],
        "latitude": vehicle_reading["latitude"],
        "longitude": vehicle_reading["longitude"],
        "speed": vehicle_reading["speed"],
        "movement_status": vehicle_reading["movement_status"],
        "geofence_status": geofence_result["geofence_status"],
        "distance_from_center_km": geofence_result["distance_from_center_km"],
        "geofence_radius_km": geofence_result["geofence_radius_km"],
        "security_status": security_result["security_status"],
        "alert_status": security_result["alert_status"],
        "alert_count": security_result["alert_count"],
        "alert_types": alert_types,
    }


def generate_and_save_vehicle_update(
    *,
    security_armed: bool = True,
    radius_km: float = DEFAULT_GEOFENCE_RADIUS_KM,
    center_latitude: float = DEFAULT_CENTER_LATITUDE,
    center_longitude: float = DEFAULT_CENTER_LONGITUDE,
    file_path: str | Path | None = None,
    rng: random.Random | None = None,
    dt: datetime | None = None,
) -> dict[str, Any]:
    """Run one complete simulated vehicle update cycle and append it to CSV.

    Steps:
        1. Generate a simulated GPS reading.
        2. Process the reading via ``process_gps_reading``.
        3. Evaluate circular geofence via ``create_geofence`` and ``check_geofence``.
        4. Evaluate rule-based security via ``evaluate_vehicle_security``.
        5. Combine results into the 12-field tracking record.
        6. Append the record to local CSV storage via ``save_tracking_record``.
    """
    target_path = HISTORY_FILE_PATH if file_path is None else file_path

    raw_gps = generate_gps_reading(
        center_lat=center_latitude,
        center_lon=center_longitude,
        rng=rng,
        dt=dt,
    )
    vehicle_reading = process_gps_reading(raw_gps)
    geofence = create_geofence(
        center_latitude=center_latitude,
        center_longitude=center_longitude,
        radius_km=radius_km,
    )
    geofence_result = check_geofence(vehicle_reading, geofence)
    security_result = evaluate_vehicle_security(
        vehicle_reading,
        geofence_result,
        security_armed=security_armed,
    )
    record = build_tracking_record(vehicle_reading, geofence_result, security_result)
    saved_path = save_tracking_record(record, file_path=target_path)

    return {
        "vehicle_reading": vehicle_reading,
        "geofence": geofence,
        "geofence_result": geofence_result,
        "security_result": security_result,
        "record": record,
        "saved_path": saved_path,
    }


def prepare_history_dataframe(records: list[dict[str, str]]) -> pd.DataFrame:
    """Prepare a display-ready Pandas DataFrame with newest records first.

    Does not mutate the input list or the underlying CSV file.
    """
    if not records:
        return pd.DataFrame(columns=list(CSV_COLUMNS))

    ordered_records = [dict(row) for row in reversed(records)]
    dataframe = pd.DataFrame(ordered_records)

    for column in NUMERIC_HISTORY_COLUMNS:
        if column in dataframe.columns:
            dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce")

    return dataframe


def _safe_parse_coordinate(value: Any, min_val: float, max_val: float) -> float | None:
    """Safely convert a CSV/dict coordinate to a bounded finite float, or None."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(numeric) or not (min_val <= numeric <= max_val):
        return None
    return numeric


def _safe_parse_timestamp(value: Any) -> datetime | None:
    """Safely parse an ISO 8601 timestamp into a comparable UTC datetime, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def parse_valid_map_records(
    records: list[dict[str, Any]],
    max_records: int = MAX_MAP_HISTORY_RECORDS,
) -> list[dict[str, Any]]:
    """Validate historical records for map display and sort oldest to newest.

    Malformed rows (missing/invalid coordinates or timestamps) are safely
    ignored without modifying the source list or CSV file. When more than
    ``max_records`` valid rows exist, only the latest ``max_records`` are kept.
    """
    valid_entries: list[tuple[datetime, dict[str, Any]]] = []

    for row in records:
        if not isinstance(row, dict):
            continue
        lat = _safe_parse_coordinate(row.get("latitude"), MIN_LATITUDE, MAX_LATITUDE)
        lon = _safe_parse_coordinate(row.get("longitude"), MIN_LONGITUDE, MAX_LONGITUDE)
        parsed_dt = _safe_parse_timestamp(row.get("timestamp"))
        if lat is None or lon is None or parsed_dt is None:
            continue

        cleaned = {
            "timestamp": str(row["timestamp"]).strip(),
            "latitude": lat,
            "longitude": lon,
            "speed": str(row.get("speed", "N/A")),
            "movement_status": str(row.get("movement_status", "N/A")),
            "geofence_status": str(row.get("geofence_status", "N/A")),
            "security_status": str(row.get("security_status", "N/A")),
            "alert_status": str(row.get("alert_status", "N/A")),
        }
        valid_entries.append((parsed_dt, cleaned))

    valid_entries.sort(key=lambda item: item[0])
    sorted_records = [entry for _, entry in valid_entries]

    if max_records > 0 and len(sorted_records) > max_records:
        return sorted_records[-max_records:]
    return sorted_records


def select_latest_vehicle_location(
    latest_update: dict[str, Any] | None,
    valid_history: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Select the latest simulated vehicle location from session state or history."""
    if latest_update is not None:
        reading = latest_update["vehicle_reading"]
        gf_result = latest_update["geofence_result"]
        sec_result = latest_update["security_result"]
        return {
            "timestamp": reading["timestamp"],
            "latitude": float(reading["latitude"]),
            "longitude": float(reading["longitude"]),
            "speed": f"{reading['speed']:.2f}",
            "movement_status": reading["movement_status"],
            "geofence_status": gf_result["geofence_status"],
            "security_status": sec_result["security_status"],
        }
    if valid_history:
        return valid_history[-1]
    return None


def get_map_center(latest_location: dict[str, Any] | None) -> tuple[float, float]:
    """Return map center coordinates (latest vehicle location or default Pune)."""
    if latest_location is not None:
        lat = _safe_parse_coordinate(latest_location.get("latitude"), MIN_LATITUDE, MAX_LATITUDE)
        lon = _safe_parse_coordinate(latest_location.get("longitude"), MIN_LONGITUDE, MAX_LONGITUDE)
        if lat is not None and lon is not None:
            return (lat, lon)
    return (DEFAULT_CENTER_LATITUDE, DEFAULT_CENTER_LONGITUDE)


def extract_route_coordinates(
    valid_history: list[dict[str, Any]],
) -> list[tuple[float, float]]:
    """Extract ordered (latitude, longitude) pairs for drawing a route PolyLine."""
    return [(row["latitude"], row["longitude"]) for row in valid_history]


def _format_vehicle_popup(record: dict[str, Any], *, heading: str) -> str:
    """Format a safe HTML popup string for a simulated vehicle marker."""
    return (
        f"<b>{html.escape(heading)}</b><br>"
        f"<b>Timestamp:</b> {html.escape(str(record.get('timestamp', 'N/A')))}<br>"
        f"<b>Latitude:</b> {record['latitude']:.6f}<br>"
        f"<b>Longitude:</b> {record['longitude']:.6f}<br>"
        f"<b>GPS-Reported Speed:</b> {html.escape(str(record.get('speed', 'N/A')))} km/h<br>"
        f"<b>Movement Status:</b> {html.escape(str(record.get('movement_status', 'N/A')))}<br>"
        f"<b>Geofence Status:</b> {html.escape(str(record.get('geofence_status', 'N/A')))}<br>"
        f"<b>Security Status:</b> {html.escape(str(record.get('security_status', 'N/A')))}"
    )


def build_vehicle_map(
    *,
    geofence: dict[str, float],
    history_records: list[dict[str, Any]],
    latest_update: dict[str, Any] | None = None,
    max_records: int = MAX_MAP_HISTORY_RECORDS,
) -> tuple[folium.Map, dict[str, Any]]:
    """Build a Folium map showing the geofence, route history, and latest vehicle."""
    valid_history = parse_valid_map_records(history_records, max_records=max_records)
    skipped_count = max(0, len(history_records) - len(valid_history)) if len(history_records) <= max_records else 0
    latest_location = select_latest_vehicle_location(latest_update, valid_history)
    center = get_map_center(latest_location)
    route_coords = extract_route_coordinates(valid_history)

    vehicle_map = folium.Map(
        location=[center[0], center[1]],
        zoom_start=13,
        control_scale=True,
    )

    # Circular geofence boundary (radius converted from km to metres)
    folium.Circle(
        location=[geofence["center_latitude"], geofence["center_longitude"]],
        radius=geofence["radius_km"] * 1000.0,
        color="#1f77b4",
        weight=2,
        dash_array="6, 6",
        fill=True,
        fill_color="#1f77b4",
        fill_opacity=0.10,
        tooltip=f"Simulated Geofence Boundary ({geofence['radius_km']} km radius)",
        popup=(
            f"<b>Configured Geofence (Simulated)</b><br>"
            f"Center: ({geofence['center_latitude']:.6f}, {geofence['center_longitude']:.6f})<br>"
            f"Radius: {geofence['radius_km']} km"
        ),
    ).add_to(vehicle_map)

    # Route PolyLine connecting valid historical points (oldest to newest)
    if len(route_coords) >= 2:
        folium.PolyLine(
            locations=route_coords,
            color="#d95f02",
            weight=3,
            opacity=0.85,
            tooltip="Simulated Vehicle Route (oldest to newest)",
        ).add_to(vehicle_map)

    # Historical GPS location markers
    for row in valid_history:
        is_latest_point = (
            latest_location is not None
            and row["timestamp"] == latest_location["timestamp"]
            and row["latitude"] == latest_location["latitude"]
            and row["longitude"] == latest_location["longitude"]
        )
        if is_latest_point:
            continue

        folium.CircleMarker(
            location=[row["latitude"], row["longitude"]],
            radius=5,
            color="#444444",
            weight=1,
            fill=True,
            fill_color="#fdae6b",
            fill_opacity=0.85,
            tooltip=f"Historical Point ({row['timestamp']})",
            popup=folium.Popup(
                _format_vehicle_popup(row, heading="Historical Simulated Location"),
                max_width=300,
            ),
        ).add_to(vehicle_map)

    # Distinct marker for the latest simulated vehicle location
    if latest_location is not None:
        marker_color = (
            "red" if latest_location.get("geofence_status") == GEOFENCE_OUTSIDE else "green"
        )
        folium.Marker(
            location=[latest_location["latitude"], latest_location["longitude"]],
            tooltip="Latest Simulated Vehicle Location",
            popup=folium.Popup(
                _format_vehicle_popup(
                    latest_location,
                    heading="Simulated Vehicle Location (Latest)",
                ),
                max_width=300,
            ),
            icon=folium.Icon(color=marker_color, icon="car", prefix="fa"),
        ).add_to(vehicle_map)

    metadata = {
        "center": center,
        "valid_history_count": len(valid_history),
        "skipped_record_count": skipped_count,
        "route_point_count": len(route_coords),
        "has_route": len(route_coords) >= 2,
        "has_latest_location": latest_location is not None,
    }
    return vehicle_map, metadata


def render_dashboard() -> None:
    """Render the interactive Streamlit vehicle tracking dashboard."""
    st.set_page_config(
        page_title="IoT-Based Vehicle Tracking & Theft Prevention System",
        layout="wide",
    )

    # 1. Project heading and description
    st.title("IoT-Based Vehicle Tracking & Theft Prevention System")
    st.markdown(
        "A Python-based **software simulation** of an IoT vehicle tracking and "
        "theft prevention system. GPS coordinates, vehicle movement, geofence "
        "checks, map markers, and security alerts are simulated locally without "
        "connecting to a real vehicle or external hardware."
    )

    # 2. Security controls and geofence settings
    st.subheader("Simulation Controls")
    control_col_1, control_col_2 = st.columns(2)

    with control_col_1:
        security_mode = st.radio(
            "Security Mode",
            options=[SECURITY_ARMED, SECURITY_DISARMED],
            index=0,
            horizontal=True,
            help="When ARMED, simulated vehicle movement triggers an unexpected movement alert.",
        )
        security_armed = security_mode == SECURITY_ARMED

    with control_col_2:
        radius_km = st.slider(
            "Geofence Radius (km)",
            min_value=0.5,
            max_value=10.0,
            value=float(DEFAULT_GEOFENCE_RADIUS_KM),
            step=0.5,
            help=(
                "Circular safe zone centered at Pune, Maharashtra "
                f"({DEFAULT_CENTER_LATITUDE}, {DEFAULT_CENTER_LONGITUDE})."
            ),
        )
        st.caption(
            f"Geofence Center: Pune, Maharashtra "
            f"({DEFAULT_CENTER_LATITUDE}, {DEFAULT_CENTER_LONGITUDE})"
        )

    # 3. Generate Vehicle Update button (only runs on explicit click)
    if st.button("Generate Vehicle Update", type="primary"):
        try:
            update_result = generate_and_save_vehicle_update(
                security_armed=security_armed,
                radius_km=radius_km,
                center_latitude=DEFAULT_CENTER_LATITUDE,
                center_longitude=DEFAULT_CENTER_LONGITUDE,
                file_path=HISTORY_FILE_PATH,
            )
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not generate or save vehicle update: {exc}")
        else:
            st.session_state["latest_update"] = update_result
            st.success("Simulated vehicle update generated and saved to local CSV history.")

    st.divider()

    # 4. Current Vehicle Status
    st.subheader("Current Vehicle Status")
    latest_update: dict[str, Any] | None = st.session_state.get("latest_update")

    if latest_update is None:
        st.info(
            "No update generated in this session yet. Click **Generate Vehicle Update** "
            "above to simulate a GPS reading and evaluate vehicle security."
        )
    else:
        reading = latest_update["vehicle_reading"]
        gf_result = latest_update["geofence_result"]
        sec_result = latest_update["security_result"]

        row_1 = st.columns(4)
        row_1[0].metric("Latitude", f"{reading['latitude']:.6f}")
        row_1[1].metric("Longitude", f"{reading['longitude']:.6f}")
        row_1[2].metric("GPS-Reported Speed", f"{reading['speed']:.2f} km/h")
        row_1[3].metric("Movement Status", reading["movement_status"])

        row_2 = st.columns(4)
        row_2[0].metric("Geofence Status", gf_result["geofence_status"])
        row_2[1].metric("Security Status", sec_result["security_status"])
        row_2[2].metric("Alert Status", sec_result["alert_status"])
        row_2[3].metric("Number of Alerts", sec_result["alert_count"])

        st.caption(
            f"Timestamp: `{reading['timestamp']}` | "
            f"Distance from Center: `{gf_result['distance_from_center_km']} km` | "
            f"Configured Radius: `{gf_result['geofence_radius_km']} km`"
        )

    st.divider()

    # 5. Security Alerts
    st.subheader("Security Alerts")
    st.caption(
        "Simulated local security alerts only — alerts indicate suspicious activity "
        "in the simulation and do not confirm actual vehicle theft."
    )

    if latest_update is None:
        st.info("Alerts for the latest simulated update will appear here.")
    else:
        sec_result = latest_update["security_result"]
        if sec_result["alert_count"] == 0:
            st.success("NORMAL — No suspicious activity detected for the latest reading.")
        else:
            for alert in sec_result["alerts"]:
                st.warning(
                    f"**{alert['alert_type']}** — {alert['message']} "
                    f"(Timestamp: `{alert['timestamp']}`)"
                )

    st.divider()

    # Load saved history once (read-only) for both Map and Tracking History Table
    try:
        history_records = load_tracking_history(file_path=HISTORY_FILE_PATH)
    except OSError as exc:
        st.error(f"Could not load tracking history: {exc}")
        return

    # 6. Vehicle Location Map & Route History
    st.subheader("Vehicle Location Map & Route History")
    st.caption(
        "This map visualizes **simulated GPS data**, not real vehicle locations. "
        "Dashed blue circle: configured geofence | Orange line: simulated route (oldest to newest) | "
        "Car pin: latest simulated vehicle location."
    )

    current_geofence = create_geofence(
        center_latitude=DEFAULT_CENTER_LATITUDE,
        center_longitude=DEFAULT_CENTER_LONGITUDE,
        radius_km=radius_km,
    )
    vehicle_map, map_meta = build_vehicle_map(
        geofence=current_geofence,
        history_records=history_records,
        latest_update=latest_update,
        max_records=MAX_MAP_HISTORY_RECORDS,
    )

    if not map_meta["has_route"]:
        st.info(
            "At least two valid tracking readings are required to draw a vehicle route. "
            "Click **Generate Vehicle Update** to add more simulated locations."
        )

    st_folium(vehicle_map, width=None, height=450, returned_objects=[])

    st.divider()

    # 7. Vehicle Tracking History
    st.subheader("Vehicle Tracking History")
    st.caption(
        f"Total saved records: **{len(history_records)}** | "
        f"Local CSV storage: `{HISTORY_FILE_PATH}`"
    )

    if not history_records:
        st.info(
            "No tracking history found yet. Click **Generate Vehicle Update** to "
            "create and save your first simulated record."
        )
    else:
        history_df = prepare_history_dataframe(history_records)
        st.dataframe(history_df, use_container_width=True, hide_index=True)

    st.divider()

    # 8. Download Vehicle Tracking History
    st.subheader("Download Vehicle Tracking History")
    try:
        csv_export_data = export_tracking_history_csv(file_path=HISTORY_FILE_PATH)
    except OSError as exc:
        st.error(f"Could not prepare tracking history for download: {exc}")
        return

    if not csv_export_data:
        st.info(
            "No saved tracking records are available to download yet. "
            "Click **Generate Vehicle Update** to record your first simulated reading."
        )
    else:
        st.caption(
            f"Download all **{len(history_records)}** saved tracking records "
            f"in the standard 12-column CSV format (`{DOWNLOAD_FILENAME}`)."
        )
        st.download_button(
            label="Download Tracking History (CSV)",
            data=csv_export_data,
            file_name=DOWNLOAD_FILENAME,
            mime=DOWNLOAD_MIME_TYPE,
        )


if __name__ == "__main__":
    render_dashboard()
