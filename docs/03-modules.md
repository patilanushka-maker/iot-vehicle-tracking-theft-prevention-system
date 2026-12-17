# 03 — Modules & Component Breakdown

> **Current Status:** Phase 9 — All 6 core modules (`gps_simulator.py`, `vehicle_monitor.py`, `geofence.py`, `theft_detector.py`, `data_manager.py` with in-memory CSV export, and `app.py` with Folium map & CSV download) are implemented and tested.

## Module Status Overview

| Module | Path | Purpose | Status |
| :--- | :--- | :--- | :--- |
| Package Init | `src/vehicle_tracking/__init__.py` | Package version (`0.1.0`) and `__all__` exports | Implemented (Phase 1) |
| GPS Simulator | `src/vehicle_tracking/gps_simulator.py` | Synthetic GPS coordinates (Pune, Maharashtra), speed, and timestamps | Implemented (Phase 2) |
| Vehicle Monitor | `src/vehicle_tracking/vehicle_monitor.py` | Input validation, `PARKED`/`MOVING` classification, structured readings, and Haversine movement tracking | Implemented (Phases 2–3) |
| Geofence | `src/vehicle_tracking/geofence.py` | Configurable circular safe-zone configuration and `INSIDE`/`OUTSIDE` boundary check | Implemented (Phase 4) |
| Theft Detector | `src/vehicle_tracking/theft_detector.py` | Local rule-based suspicious activity detector (`UNEXPECTED_MOVEMENT`, `GEOFENCE_EXIT`) | Implemented (Phase 5) |
| Data Manager | `src/vehicle_tracking/data_manager.py` | Local CSV append, read-only loader, and in-memory CSV export (`data/vehicle_tracking_history.csv`) via Python `csv` | Implemented (Phases 6 & 9) |
| Dashboard App | `src/vehicle_tracking/app.py` | Interactive Streamlit + Folium dashboard with CSV download (`streamlit run src/vehicle_tracking/app.py`) | Implemented (Phases 7–9) |

---

## Implemented Functions (Phase 2)

### `src/vehicle_tracking/gps_simulator.py`
- `generate_latitude(center_lat=18.5204, delta=0.02, rng=None) -> float`
- `generate_longitude(center_lon=73.8567, delta=0.02, rng=None) -> float`
- `generate_coordinates(center_lat=18.5204, center_lon=73.8567, delta=0.02, rng=None) -> tuple[float, float]`
- `generate_speed(min_speed=0.0, max_speed=100.0, rng=None) -> float`
- `generate_timestamp(dt=None) -> str`
- `generate_gps_reading(...) -> dict[str, Any]`

### `src/vehicle_tracking/vehicle_monitor.py`
- **Phase 2 Functions:**
  - `validate_timestamp(timestamp) -> str`
  - `validate_coordinates(latitude, longitude) -> tuple[float, float]`
  - `validate_speed(speed) -> float`
  - `determine_movement_status(speed) -> str` (`"PARKED"` if `speed == 0.0`, else `"MOVING"`)
  - `create_vehicle_reading(timestamp, latitude, longitude, speed) -> dict[str, Any]`
  - `process_gps_reading(gps_reading) -> dict[str, Any]`
  - `get_simulated_vehicle_reading(...) -> dict[str, Any]`
- **Phase 3 Functions (Movement Tracking):**
  - `calculate_distance_km(previous_reading, current_reading) -> float` — Haversine great-circle distance in kilometres.
  - `calculate_elapsed_seconds(previous_reading, current_reading) -> float` — Positive time difference in seconds between timezone-aware ISO 8601 timestamps.
  - `analyze_movement(previous_reading, current_reading) -> dict[str, float]` — Returns `{"distance_km", "elapsed_seconds", "average_speed_kmh"}`.

### `src/vehicle_tracking/geofence.py`
- **Phase 4 Functions (Circular Geofencing):**
  - `create_geofence(center_latitude=18.5204, center_longitude=73.8567, radius_km=2.0) -> dict[str, float]` — Validates coordinates and positive finite radius, returning `{"center_latitude", "center_longitude", "radius_km"}`.
  - `check_geofence(vehicle_reading, geofence) -> dict[str, Any]` — Reuses `calculate_distance_km` from `vehicle_monitor.py` and returns `{"geofence_status", "distance_from_center_km", "geofence_radius_km"}` (`"INSIDE"` if `distance <= radius`, else `"OUTSIDE"`).

### `src/vehicle_tracking/theft_detector.py`
- **Phase 5 Functions (Rule-Based Theft Detection):**
  - `create_alert(alert_type, message, timestamp) -> dict[str, str]` — Builds a validated alert dictionary.
  - `evaluate_vehicle_security(vehicle_reading, geofence_result, security_armed=True) -> dict[str, Any]` — Validates inputs (strict boolean `security_armed`) and returns `{"security_status", "alert_status", "alert_count", "alerts"}`. Local simulation only; no external notification channels.

### `src/vehicle_tracking/data_manager.py`
- **Phase 6 Functions (Local CSV Storage):**
  - `save_tracking_record(record, file_path=None) -> Path` — Validates all 12 fields, creates parent directories and header row on new/empty files, and appends one row to `data/vehicle_tracking_history.csv` (or custom path) without overwriting existing records.
  - `load_tracking_history(file_path=None) -> list[dict[str, str]]` — Returns `[]` for missing/empty files; otherwise returns all rows as string-valued dictionaries without modifying the file.
- **Phase 9 Function (In-Memory CSV Export):**
  - `export_tracking_history_csv(file_path=None) -> str` — Reuses `load_tracking_history()` and `CSV_COLUMNS` to build an in-memory CSV string containing all saved records (returns `""` if missing or empty; never writes to disk or modifies the original CSV).

### `src/vehicle_tracking/app.py`
- **Phase 7 Functions (Interactive Streamlit Dashboard):**
  - `build_tracking_record(vehicle_reading, geofence_result, security_result) -> dict[str, Any]` — Combines module outputs into the 12-field CSV record.
  - `generate_and_save_vehicle_update(...) -> dict[str, Any]` — Runs one simulated GPS → monitor → geofence → theft detector → CSV save cycle.
  - `prepare_history_dataframe(records) -> pd.DataFrame` — Reverses records (newest first) and converts numeric columns for display without mutating the source data.
  - `render_dashboard() -> None` — Renders the Streamlit UI (guarded under `if __name__ == "__main__":`).
- **Phase 8 Functions (Folium Map & Route Visualization):**
  - `parse_valid_map_records(records, max_records=500) -> list[dict[str, Any]]` — Safely parses coordinates/timestamps, skips malformed rows without modifying CSV, sorts oldest to newest, and caps to the latest 500 records.
  - `select_latest_vehicle_location(latest_update, valid_history) -> dict[str, Any] | None` — Picks the latest simulated vehicle position.
  - `get_map_center(latest_location) -> tuple[float, float]` — Returns latest vehicle location or default Pune coordinates (`18.5204, 73.8567`).
  - `extract_route_coordinates(valid_history) -> list[tuple[float, float]]` — Builds ordered coordinate pairs for the route `PolyLine`.
  - `build_vehicle_map(geofence, history_records, latest_update=None, max_records=500) -> tuple[folium.Map, dict[str, Any]]` — Constructs the Folium map with geofence circle, route PolyLine, historical markers, and distinct latest vehicle marker.
