# 03 — Testing Strategy

## Testing Tool

This project uses **Pytest** for automated testing. All test files live inside the `tests/` directory and mirror the modules inside `src/vehicle_tracking/`.

---

## What Is Tested Across Phases

| Phase | Test Focus | Status |
| :--- | :--- | :--- |
| **Phase 1** | Directory structure, `requirements.txt`, and clean imports of `vehicle_tracking` and all submodules. | Completed |
| **Phase 2** | `tests/test_gps_simulator.py` (latitude, longitude, coordinate boundaries, speed `0–100 km/h`, ISO timestamps, deterministic seeded output) and `tests/test_vehicle_monitor.py` (`PARKED` vs `MOVING` status, invalid input handling, complete 5-field reading structure). | Completed |
| **Phase 3** | `tests/test_movement_tracking.py` (Haversine distance for different/identical points, elapsed time across compatible timezone-aware timestamps, average speed calculation, rejection of invalid coordinates/timestamps/out-of-order/identical timestamps/missing fields/invalid numeric types, and regression check for `PARKED`/`MOVING`). | Completed |
| **Phase 4** | `tests/test_geofence.py` (vehicle at center, inside, outside, and on exact boundary; Haversine distance check; invalid lat/lon; zero/negative/non-finite radius; boolean/string/None numeric inputs; missing reading fields; invalid geofence config; regression check for GPS & movement tracking). | Completed |
| **Phase 5** | `tests/test_theft_detector.py` (all armed/disarmed × parked/moving × inside/outside combinations, alert counts & timestamps, strict boolean validation for `security_armed`, invalid movement/geofence statuses, missing fields, invalid timestamps, and regression checks for Phases 2–4). | Completed |
| **Phase 6** | `tests/test_data_manager.py` (using `tmp_path` isolation: creating new CSV, verifying 12-column header order, appending single & multiple records without overwriting, loading strings read-only, missing/empty file handling, creating missing parent directories, custom paths, and rejecting missing fields, invalid numbers/statuses/alert counts/paths). | Completed |
| **Phase 7** | `tests/test_app_helpers.py` (deterministic tests for `build_tracking_record`, 12-field structure, alert type formatting, `generate_and_save_vehicle_update` using `tmp_path`, `prepare_history_dataframe` newest-first ordering and numeric conversion) + Streamlit headless startup & `/_stcore/health` HTTP 200 verification. | Completed |
| **Phase 8** | `tests/test_map_visualization.py` (deterministic tests for default Pune map center, latest location selection, coordinate conversion, malformed row skipping, oldest-to-newest timestamp sorting, `max_records` capping, route coordinate extraction, empty/single/multi-record map construction) + Streamlit startup & health check. | Completed |
| **Phase 9** | `tests/test_csv_export.py` (deterministic `tmp_path` tests verifying exact 12-column header names & order, multi-record export parity, empty/header-only/missing CSV handling, zero modification to original CSV & no extra files created, and full export beyond the 500-record map display cap) + Streamlit startup & health check. | Completed |
| **Phase 10 (Final Audit)** | Full regression validation (196 passing tests), Python syntax check (`compileall`), package import check, Streamlit startup & `/_stcore/health` HTTP 200 verification, CSV non-modification checks, and personal-path/secret scan across all tracked files. | Completed |

---

## How to Run Tests Locally

From the project root directory (with `src` on `PYTHONPATH`):

```powershell
$env:PYTHONPATH = "src"
pytest
```

To run a quick import check in Phase 1:

```powershell
$env:PYTHONPATH = "src"
python -c "import vehicle_tracking; from vehicle_tracking import app, gps_simulator, vehicle_monitor, geofence, theft_detector, data_manager; print('All imports succeeded')"
```

---

## Testing Principles

- **Fast & Deterministic:** Tests use fixed/seeded simulated coordinates so results are repeatable.
- **Isolated:** CSV tests write to Pytest's `tmp_path` fixture so real files in `data/` are never overwritten.
- **Beginner-Friendly:** Each test has a clear, descriptive name explaining the expected behavior.
