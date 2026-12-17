# 05 — Execution & Validation Log

## Phase 1 — Project Structure & Documentation

### What Was Implemented
- Created the `src/` layout directory structure:
  - `src/vehicle_tracking/`
  - `data/`
  - `tests/`
  - `screenshots/`
  - `docs/`
  - `technical-docs/`
- Created initial placeholder Python modules inside `src/vehicle_tracking/`:
  - `__init__.py`, `app.py`, `gps_simulator.py`, `vehicle_monitor.py`, `geofence.py`, `theft_detector.py`, `data_manager.py`
- Created root files: `requirements.txt`, `.gitignore`, `LICENSE`, `README.md`.
- Created beginner-friendly technical documentation in `technical-docs/`:
  - `01-project-overview.md`, `02-system-architecture.md`, `03-testing.md`
- Updated `docs/` files to reflect the software-simulation scope.

### Validation
- **Directory & File Verification:** Confirmed all required directories (`src/vehicle_tracking/`, `data/`, `tests/`, `screenshots/`, `docs/`, `technical-docs/`) and all required files exist via `Get-ChildItem -Recurse -Force`.
- **`requirements.txt` Check:** Verified minimal dependency list (`streamlit`, `pandas`, `folium`, `pytest`).
- **Python Import Check:** Executed `$env:PYTHONPATH = "src"; python -c "import vehicle_tracking; from vehicle_tracking import app, gps_simulator, vehicle_monitor, geofence, theft_detector, data_manager; ..."` — exited with code `0`, printed `version: 0.1.0` and all 6 exported modules.
- **Restriction Compliance:** No application logic implemented yet; no databases, cloud services, MQTT, hardware/ignition/relay control, or GitHub repository created.

---

## Phase 2 — GPS & Vehicle Data Simulation

### What Was Implemented
- Implemented `src/vehicle_tracking/gps_simulator.py`:
  - `generate_latitude`, `generate_longitude`, `generate_coordinates`, `generate_speed`, `generate_timestamp`, `generate_gps_reading`
  - Defaults to Pune, Maharashtra (`18.5204, 73.8567`, `delta=0.02`), speed in `[0.0, 100.0]` km/h, ISO 8601 UTC timestamps, optional `rng` for deterministic simulation.
- Implemented `src/vehicle_tracking/vehicle_monitor.py`:
  - `validate_timestamp`, `validate_coordinates`, `validate_speed`, `determine_movement_status`, `create_vehicle_reading`, `process_gps_reading`, `get_simulated_vehicle_reading`
  - Classifies `speed == 0.0` as `PARKED` and `speed > 0.0` as `MOVING`, returning a standardized 5-field dictionary (`timestamp`, `latitude`, `longitude`, `speed`, `movement_status`).
- Added unit tests in `tests/test_gps_simulator.py` and `tests/test_vehicle_monitor.py`.
- Updated `README.md`, `technical-docs/01-project-overview.md`, `technical-docs/02-system-architecture.md`, `technical-docs/03-testing.md`, and `docs/`.

### Validation
- **Python Syntax Check:** `python -m py_compile` across all `src/vehicle_tracking/*.py` and `tests/*.py` files — passed (exit code `0`).
- **Package Import & Sample Output:** Imported `vehicle_tracking` and all 6 submodules (`version: 0.1.0`); sample generated reading:
  `{'timestamp': '2026-12-17T11:53:57+00:00', 'latitude': 18.510495, 'longitude': 73.865709, 'speed': 75.79, 'movement_status': 'MOVING'}`
- **Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **52 passed in 0.11s** (0 failed, 0 skipped).
- **Restriction Compliance:** No geofencing, theft detection, dashboard UI, hardware, MQTT, GSM, cloud services, or extra dependencies added.

---

## Phase 3 — Vehicle Movement Tracking

### What Was Implemented
- Extended `src/vehicle_tracking/vehicle_monitor.py` without changing the existing five-field GPS reading structure:
  - `calculate_distance_km(previous_reading, current_reading)` — Haversine great-circle distance in km (`EARTH_RADIUS_KM = 6371.0`).
  - `calculate_elapsed_seconds(previous_reading, current_reading)` — Time elapsed in seconds between compatible timezone-aware ISO 8601 timestamps (rejecting naive, invalid, identical, or out-of-order timestamps).
  - `analyze_movement(previous_reading, current_reading)` — Returns `{"distance_km", "elapsed_seconds", "average_speed_kmh"}`.
- Added deterministic unit tests in `tests/test_movement_tracking.py` (25 new test cases).
- Updated `README.md`, `technical-docs/02-system-architecture.md`, `technical-docs/03-testing.md`, and `docs/` (`02-data-flow.md`, `03-modules.md`, `04-dataset-and-model.md`, `05-execution-and-validation-log.md`) clearly distinguishing GPS-reported speed (`speed`) from calculated average speed (`average_speed_kmh`).

### Validation
- **Python Syntax Validation:** `python -m compileall -q src tests` — passed (exit code `0`).
- **Package Import & Movement Example:** Imported `vehicle_tracking` (`0.1.0`) and `vehicle_monitor` movement functions cleanly. Example output:
  - `r1`: `{'timestamp': '2026-12-17T10:00:00+00:00', 'latitude': 18.5204, 'longitude': 73.8567, 'speed': 32.0, 'movement_status': 'MOVING'}`
  - `r2`: `{'timestamp': '2026-12-17T10:02:00+00:00', 'latitude': 18.5304, 'longitude': 73.8567, 'speed': 38.0, 'movement_status': 'MOVING'}`
  - `analyze_movement(r1, r2)`: `{'distance_km': 1.1119, 'elapsed_seconds': 120.0, 'average_speed_kmh': 33.36}`
- **Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **77 passed in 0.12s** (0 failed, 0 skipped).
- **Restriction Compliance:** No geofencing, theft detection, CSV storage, dashboard, hardware/MQTT/cloud, or extra dependencies added.

---

## Phase 4 — Circular Geofencing

### What Was Implemented
- Implemented `src/vehicle_tracking/geofence.py`:
  - `create_geofence(center_latitude=18.5204, center_longitude=73.8567, radius_km=2.0)` — Validates center coordinates and positive finite radius, returning `{"center_latitude", "center_longitude", "radius_km"}`.
  - `check_geofence(vehicle_reading, geofence)` — Reuses `calculate_distance_km` from `vehicle_monitor.py` and returns `{"geofence_status", "distance_from_center_km", "geofence_radius_km"}` (`INSIDE` when `distance <= radius`, `OUTSIDE` when `distance > radius`).
- Added deterministic unit tests in `tests/test_geofence.py` (25 new test cases).
- Updated `README.md`, `technical-docs/01-project-overview.md`, `technical-docs/02-system-architecture.md`, `technical-docs/03-testing.md`, and `docs/` (`02-data-flow.md`, `03-modules.md`, `04-dataset-and-model.md`, `05-execution-and-validation-log.md`).

### Validation
- **Python Syntax Validation:** `python -m compileall -q src tests` — passed (exit code `0`).
- **Package Import & Examples:** Imported `vehicle_tracking` (`0.1.0`) and `geofence` cleanly.
  - Default geofence: `{'center_latitude': 18.5204, 'center_longitude': 73.8567, 'radius_km': 2.0}`
  - `INSIDE` example (`18.5304, 73.8567`): `{'geofence_status': 'INSIDE', 'distance_from_center_km': 1.1119, 'geofence_radius_km': 2.0}`
  - `OUTSIDE` example (`18.5504, 73.8567`): `{'geofence_status': 'OUTSIDE', 'distance_from_center_km': 3.3358, 'geofence_radius_km': 2.0}`
- **Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **102 passed in 0.19s** (0 failed, 0 skipped).
- **Restriction Compliance:** No theft detection/alerts, CSV storage, dashboard/map, hardware/ESP32/GSM/MQTT/cloud, ignition/immobilization, or extra dependencies added. Existing 5-field reading structure and movement tracking unchanged.

---

## Phase 5 — Rule-Based Theft Detection

### What Was Implemented
- Implemented `src/vehicle_tracking/theft_detector.py`:
  - `create_alert(alert_type, message, timestamp)` — Creates a validated local alert dictionary.
  - `evaluate_vehicle_security(vehicle_reading, geofence_result, security_armed=True)` — Evaluates:
    - Rule 1: `security_armed is True` and `movement_status == "MOVING"` → `UNEXPECTED_MOVEMENT` (`"Vehicle movement detected while security is armed."`).
    - Rule 2: `geofence_status == "OUTSIDE"` → `GEOFENCE_EXIT` (`"Vehicle is outside the configured geofence."`), active even when disarmed.
  - Reuses existing validators (`validate_timestamp`, `validate_coordinates`, `validate_speed`) and strictly enforces real `bool` for `security_armed`.
- Added deterministic unit tests in `tests/test_theft_detector.py` (34 new test cases).
- Updated `README.md`, `technical-docs/01-project-overview.md`, `technical-docs/02-system-architecture.md`, `technical-docs/03-testing.md`, and `docs/` (`02-data-flow.md`, `03-modules.md`, `04-dataset-and-model.md`, `05-execution-and-validation-log.md`) with clear disclosures that alerts are local Python simulation outputs indicating suspicious activity (not confirmed theft).

### Validation
- **Python Syntax Validation:** `python -m compileall -q src tests` — passed (exit code `0`).
- **Package Import & Security Examples:** Imported `vehicle_tracking` (`0.1.0`) and `theft_detector` cleanly.
  - Normal result (`ARMED` + `PARKED` + `INSIDE`): `{'security_status': 'ARMED', 'alert_status': 'NORMAL', 'alert_count': 0, 'alerts': []}`
  - Suspicious activity result (`ARMED` + `MOVING` + `OUTSIDE`): `{'security_status': 'ARMED', 'alert_status': 'ALERT', 'alert_count': 2, 'alerts': [{'alert_type': 'UNEXPECTED_MOVEMENT', 'message': 'Vehicle movement detected while security is armed.', 'timestamp': '2026-12-17T10:35:00+00:00'}, {'alert_type': 'GEOFENCE_EXIT', 'message': 'Vehicle is outside the configured geofence.', 'timestamp': '2026-12-17T10:35:00+00:00'}]}`
- **Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **136 passed in 0.25s** (0 failed, 0 skipped).
- **Restriction Compliance:** No SMS/email/push notifications, hardware/ESP32/GSM/MQTT/cloud, immobilization/ignition control, CSV storage, dashboard/map, ML/AI prediction, or extra dependencies added. Existing 5-field reading structure and Phases 1–4 functionality preserved.

---

## Phase 6 — Local CSV Tracking History

### What Was Implemented
- Implemented `src/vehicle_tracking/data_manager.py` using Python's built-in `csv` module and `pathlib.Path`:
  - `save_tracking_record(record, file_path=None)` — Validates all 12 required columns, creates missing parent directories and header row on new/empty files, converts alert types to a readable comma-separated string (`""` when empty), and appends to `data/vehicle_tracking_history.csv` (or custom path) without overwriting existing records.
  - `load_tracking_history(file_path=None)` — Returns `[]` for missing/empty files; otherwise returns all rows as string-valued dictionaries without modifying the file.
- Added isolated unit tests in `tests/test_data_manager.py` (38 new test cases using `tmp_path`).
- Updated `README.md`, `technical-docs/01-project-overview.md`, `technical-docs/02-system-architecture.md`, `technical-docs/03-testing.md`, and `docs/` (`02-data-flow.md`, `03-modules.md`, `04-dataset-and-model.md`, `05-execution-and-validation-log.md`) with clear local-storage disclosures and an integration example.

### Validation
- **Python Syntax Validation:** `python -m compileall -q src tests` — passed (exit code `0`).
- **Package Import & Temp CSV Demo:** Imported `vehicle_tracking` (`0.1.0`) and `data_manager` cleanly; verified all 12 ordered columns and round-trip save/load in a temporary directory without touching `data/vehicle_tracking_history.csv`.
- **Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **174 passed in 0.45s** (0 failed, 0 skipped).
- **Data Isolation Check:** Confirmed `data/` contains only `.gitkeep` (real tracking CSV was not created/modified by tests).
- **Restriction Compliance:** No Streamlit dashboard, map visualization, CSV download, DB/cloud storage, hardware/MQTT/notifications, ignition/immobilization, or extra dependencies added. Phases 1–5 preserved unchanged.

---

## Phase 7 — Interactive Streamlit Dashboard

### What Was Implemented
- Implemented `src/vehicle_tracking/app.py`:
  - `build_tracking_record(vehicle_reading, geofence_result, security_result)` — Combines outputs into the 12-field CSV record.
  - `generate_and_save_vehicle_update(...)` — Runs one GPS → monitor → geofence → theft detector → CSV save cycle.
  - `prepare_history_dataframe(records)` — Orders newest-first and converts numeric columns for display without mutating the CSV file.
  - `render_dashboard()` — Renders heading/description, `ARMED`/`DISARMED` security mode, configurable Pune geofence radius (`0.5–10.0 km`, default `2.0 km`), **Generate Vehicle Update** button, 8 current status metrics, simulated security alerts section, and local CSV tracking history table.
- Added unit tests for non-UI dashboard helpers in `tests/test_app_helpers.py` (6 new test cases using `tmp_path`).
- Updated `README.md`, `technical-docs/01-project-overview.md`, `technical-docs/02-system-architecture.md`, `technical-docs/03-testing.md`, and `docs/` (`02-data-flow.md`, `03-modules.md`, `04-dataset-and-model.md`, `05-execution-and-validation-log.md`) including the exact launch command `streamlit run src/vehicle_tracking/app.py`.

### Validation
- **Python Syntax Validation:** `python -m compileall -q src tests` — passed (exit code `0`).
- **Package Import & No Auto-Write Check:** Imported `vehicle_tracking` (`0.1.0`) and `app` cleanly; `csv_exists_after_import=False`.
- **Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **180 passed in 1.90s** (0 failed, 0 skipped).
- **Streamlit Startup & Health Check:** Launched `streamlit run src/vehicle_tracking/app.py --server.headless true --server.port 8509`, verified `/_stcore/health` returned **HTTP 200 (`ok`)** and `/` returned **HTTP 200**, zero import/runtime errors, stopped server cleanly, and confirmed `csv_exists_after_launch=False`.
- **Restriction Compliance:** No map/route visualization, CSV download button, external APIs, hardware/MQTT/cloud, notifications, login, or extra dependencies added. Phases 1–6 preserved unchanged.

---

## Phase 8 — Interactive Folium Map & Route History

### What Was Implemented
- Added `streamlit-folium` to `requirements.txt` and installed `folium` (`0.20.0`) + `streamlit-folium` (`0.26.2`).
- Extended `src/vehicle_tracking/app.py` with reusable map/route preparation helpers and the **Vehicle Location Map & Route History** dashboard section (placed after Current Vehicle Status & Security Alerts, before Vehicle Tracking History):
  - `parse_valid_map_records(records, max_records=500)` — Safely validates coordinates/timestamps, skips malformed rows without modifying CSV, sorts oldest to newest, and caps to the latest 500 valid records.
  - `select_latest_vehicle_location(latest_update, valid_history)` — Picks latest simulated vehicle position from session state or newest valid history.
  - `get_map_center(latest_location)` — Centers on latest vehicle location or default Pune (`18.5204, 73.8567`).
  - `extract_route_coordinates(valid_history)` — Builds ordered `(lat, lon)` list for `folium.PolyLine`.
  - `build_vehicle_map(...)` — Renders dashed blue circular geofence (`radius_km * 1000` m), orange oldest-to-newest route `PolyLine` (when `>= 2` valid locations), historical `CircleMarker` points with popups, and a distinct latest simulated vehicle `Marker` (green inside / red outside) with full telemetry popup.
- Added deterministic unit tests in `tests/test_map_visualization.py` (9 new test cases).
- Updated `README.md`, `technical-docs/01-project-overview.md`, `technical-docs/02-system-architecture.md`, `technical-docs/03-testing.md`, and `docs/` (`02-data-flow.md`, `03-modules.md`, `04-dataset-and-model.md`, `05-execution-and-validation-log.md`).

### Validation
- **Python Syntax Validation:** `python -m compileall -q src tests` — passed (exit code `0`).
- **Package Import & Auto-Write Check:** Imported `folium` (`0.20.0`), `streamlit_folium`, `vehicle_tracking` (`0.1.0`), and `app` cleanly; `csv_exists_after_import=False`.
- **Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **189 passed in 2.32s** (0 failed, 0 skipped).
- **Streamlit Startup & Health Check:** Launched `streamlit run src/vehicle_tracking/app.py --server.headless true --server.port 8510`, verified `/_stcore/health` returned **HTTP 200 (`ok`)** and `/` returned **HTTP 200**, zero import/runtime errors, stopped server cleanly, and confirmed `csv_exists_after_launch=False`.
- **Restriction Compliance:** No CSV download, real GPS/hardware, external/paid map APIs, GSM/MQTT/cloud, notifications, immobilization, authentication, or unnecessary dependencies added. Phases 1–7 preserved unchanged.

---

## Phase 9 — CSV Download Feature

### What Was Implemented
- Added `export_tracking_history_csv(file_path=None) -> str` in `src/vehicle_tracking/data_manager.py`:
  - Reuses `load_tracking_history()` and `CSV_COLUMNS` to serialize all saved records in memory (`io.StringIO` + `csv.DictWriter`), preserving all 12 column names and order.
  - Returns `""` when the CSV file is missing or contains no records; never creates a second CSV file on disk or modifies the original CSV.
- Added the **Download Vehicle Tracking History** section in `src/vehicle_tracking/app.py` (placed right after **Vehicle Tracking History**):
  - Uses `st.download_button` (`file_name="vehicle_tracking_history.csv"`, `mime="text/csv"`) exporting all saved records (not capped to the 500-point map display limit).
  - Displays a helpful informational message instead of an empty download button when no saved records exist.
- Added deterministic tests in `tests/test_csv_export.py` (7 new test cases using `tmp_path`).
- Updated `README.md`, `technical-docs/01-project-overview.md`, `technical-docs/02-system-architecture.md`, `technical-docs/03-testing.md`, and `docs/` (`02-data-flow.md`, `03-modules.md`, `05-execution-and-validation-log.md`).

### Validation
- **Python Syntax Validation:** `python -m compileall -q src tests` — passed (exit code `0`).
- **Package Import & Auto-Write Check:** Imported `vehicle_tracking` (`0.1.0`), `app`, and `data_manager.export_tracking_history_csv`; `csv_exists_after_import=False`.
- **Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **196 passed in 2.57s** (0 failed, 0 skipped — 7 new CSV export tests + all 189 Phase 1–8 tests).
- **Streamlit Startup & Health Check:** Launched `streamlit run src/vehicle_tracking/app.py --server.headless true --server.port 8511`, verified `/_stcore/health` returned **HTTP 200 (`ok`)** and `/` returned **HTTP 200**, zero import/runtime errors, stopped server cleanly, and confirmed `csv_exists_after_launch=False`.
- **Original CSV Integrity:** Verified via `test_export_does_not_modify_original_csv_or_create_extra_files` that file bytes remain identical before/after export and no extra files are created.
- **Restriction Compliance:** No features beyond CSV download/export, no hardware/cloud/API/auth/notifications, no CSV schema changes, Phases 1–8 preserved unchanged.

---

## Phase 10 — Final Quality Audit & GitHub Readiness

### Audit & Fixes Applied
- Audited complete project structure (`src/vehicle_tracking/`, `tests/`, `docs/`, `technical-docs/`, `data/`, `screenshots/`, root files) — no temporary, obsolete, or duplicate files present.
- Updated `.gitignore` to also exclude `*.tmp` and `.streamlit/`.
- Updated `README.md` with an explicit **Known Limitations** section, cross-platform setup instructions (PowerShell + macOS/Linux), and Phase 10 completion status.
- Updated stale Phase 1/8 status text in `docs/README.md`, `docs/01-architecture.md`, `docs/04-dataset-and-model.md`, `technical-docs/01-project-overview.md`, and `technical-docs/03-testing.md`.
- Verified consistent software-simulation disclosures across all code and documentation (no real hardware, vehicle connection, confirmed theft, notifications, or immobilization claims).

### Final Validation
- **Python Syntax Validation:** `python -m compileall -q src tests` — passed (exit code `0`).
- **Package Import & Auto-Write Check:** All 6 modules import cleanly (`0.1.0`); `csv_exists_after_import=False`.
- **Complete Pytest Suite:** `$env:PYTHONPATH = "src"; pytest -v` — **196 passed in 2.29s** (0 failed, 0 skipped).
- **Streamlit Startup & Health Check:** Launched headless on `127.0.0.1:8512` — `/_stcore/health` returned **HTTP 200 (`ok`)**, `/` returned **HTTP 200**, zero import/runtime errors, server stopped cleanly, `csv_exists_after_launch=False`.
- **CSV Export Integrity:** Verified in `tests/test_csv_export.py` that export preparation does not modify the original CSV or create extra files.
- **Personal Paths & Secrets Scan:** Zero hardcoded local paths, credentials, API keys, passwords, or tokens found across all tracked project files.
- **GitHub Readiness:** Confirmed MIT `LICENSE`, complete `requirements.txt`, clean `.gitignore`, reproducible setup commands, and no GitHub repository created or pushed.
