# 02 — System Architecture

## High-Level Design

The project uses a clean **`src/` Python package layout** where each responsibility lives in its own small, focused module inside `src/vehicle_tracking/`. This separation makes the system easy to read, test, and extend.

```text
+--------------------+     simulated GPS     +----------------------+
|  gps_simulator.py  | --------------------> |  vehicle_monitor.py  |
+--------------------+                       +----------+-----------+
                                                        |
                                   current position     |     telemetry history
                                   +--------------------+--------------------+
                                   |                                         |
                                   v                                         v
                         +-------------------+                     +-------------------+
                         |    geofence.py    |                     |  data_manager.py  |
                         +---------+---------+                     +---------+---------+
                                   |                                         |
                          boundary | status                            read / write
                                   v                                         v
                         +-------------------+                     +-------------------+
                         | theft_detector.py |                     |   data/*.csv      |
                         +---------+---------+                     +-------------------+
                                   |
                            alerts | & status
                                   v
                         +-------------------+
                         |      app.py       |
                         | Streamlit + Folium|
                         +-------------------+
```

---

## Module Responsibilities

| Module | Role | Status |
| :--- | :--- | :--- |
| `__init__.py` | Marks `vehicle_tracking` as an importable Python package and exposes version metadata. | Implemented (Phase 1) |
| `gps_simulator.py` | Produces synthetic GPS readings (latitude, longitude around Pune, Maharashtra, speed `0–100 km/h`, and UTC ISO 8601 timestamp). | Implemented (Phase 2) |
| `vehicle_monitor.py` | Validates GPS inputs, determines `PARKED` vs. `MOVING` status, returns structured 5-field readings, and compares two consecutive readings to calculate distance, elapsed time, and average speed. | Implemented (Phases 2–3) |
| `geofence.py` | Defines a configurable circular safe zone around a center point (default Pune, 2.0 km) and checks whether a simulated vehicle reading is `INSIDE` or `OUTSIDE` using Haversine distance. | Implemented (Phase 4) |
| `theft_detector.py` | Evaluates rule-based security conditions (`UNEXPECTED_MOVEMENT` and `GEOFENCE_EXIT`) using movement status, geofence status, and a strict boolean `security_armed` mode to produce local simulated alerts. | Implemented (Phase 5) |
| `data_manager.py` | Validates, appends, loads, and prepares in-memory CSV exports of 12-column vehicle tracking records from `data/vehicle_tracking_history.csv` using Python's built-in `csv` module. | Implemented (Phases 6 & 9) |
| `app.py` | Runs the interactive Streamlit dashboard (`streamlit run src/vehicle_tracking/app.py`) to trigger simulated updates, display status metrics/alerts, render the Folium map & route history (`streamlit-folium`), browse local CSV history, and download the complete tracking history as CSV. | Implemented (Phases 7–9) |

---

## Standard Vehicle Reading Data Structure (Phase 2)

Every reading returned by `vehicle_monitor.py` uses a consistent 5-field Python dictionary:

| Field | Type | Description |
| :--- | :--- | :--- |
| `timestamp` | `str` | ISO 8601 UTC timestamp (seconds precision, e.g., `"2026-12-17T12:00:00+00:00"`). |
| `latitude` | `float` | Simulated latitude in decimal degrees (rounded to 6 decimals; defaults near Pune `18.5204`). |
| `longitude` | `float` | Simulated longitude in decimal degrees (rounded to 6 decimals; defaults near Pune `73.8567`). |
| `speed` | `float` | **GPS-reported speed** in km/h between `0.0` and `100.0` (rounded to 2 decimals). |
| `movement_status` | `str` | `"PARKED"` when `speed == 0.0`, or `"MOVING"` when `speed > 0.0`. |

---

## Movement Analysis Output (Phase 3)

Comparing two consecutive readings with `analyze_movement(previous_reading, current_reading)` returns:

| Field | Type | Description |
| :--- | :--- | :--- |
| `distance_km` | `float` | Straight-line great-circle distance between the two coordinates using the Haversine formula (km). |
| `elapsed_seconds` | `float` | Time difference between the two timezone-aware ISO 8601 timestamps (seconds, strictly `> 0`). |
| `average_speed_kmh` | `float` | **Calculated average speed** over the interval: `(distance_km / elapsed_seconds) * 3600`. |

### GPS-Reported Speed vs. Calculated Average Speed
- **GPS-reported speed (`speed`)** is the instantaneous speed value attached to a single simulated reading.
- **Calculated average speed (`average_speed_kmh`)** is computed from how far the vehicle actually moved between two consecutive GPS points divided by the time elapsed between them. Comparing the two is useful in real tracking systems to spot GPS glitches or spoofed readings.

---

## Circular Geofencing (Phase 4)

A **geofence** is a virtual perimeter drawn around a real-world location. In this simulation, we model it as a circle defined by a center coordinate `(center_latitude, center_longitude)` and a positive `radius_km`:

1. `create_geofence(center_latitude, center_longitude, radius_km)` validates the coordinates and radius (defaulting to Pune, `18.5204, 73.8567`, with a `2.0 km` radius).
2. `check_geofence(vehicle_reading, geofence)` reuses `calculate_distance_km` (Haversine formula) from `vehicle_monitor.py` to measure `distance_from_center_km`:
   - If `distance_from_center_km <= radius_km` → **`INSIDE`**
   - If `distance_from_center_km > radius_km` → **`OUTSIDE`**
3. **Why is the radius configurable?** A single fixed radius would not fit every use case — a parked car in a driveway might use a tight `0.2 km` boundary, while a local fleet vehicle might use `5.0 km` or `20.0 km`.

| Output Field | Type | Description |
| :--- | :--- | :--- |
| `geofence_status` | `str` | `"INSIDE"` or `"OUTSIDE"` |
| `distance_from_center_km` | `float` | Haversine distance from the geofence center (km) |
| `geofence_radius_km` | `float` | Configured radius of the circular boundary (km) |

---

## Rule-Based Theft Detection (Phase 5)

**Rule-based detection** uses clear, predictable conditions to flag suspicious vehicle situations without machine learning:

1. **Security Mode (`security_armed: bool`):**
   - `True` (`ARMED`): The vehicle is expected to remain parked; movement is suspicious.
   - `False` (`DISARMED`): The vehicle is authorized to move normally inside the safe zone.
2. **Rules Evaluated by `evaluate_vehicle_security(vehicle_reading, geofence_result, security_armed=True)`:**
   - **Rule 1 (`UNEXPECTED_MOVEMENT`):** Triggered when `security_armed is True` and `movement_status == "MOVING"`.
     - Message: `"Vehicle movement detected while security is armed."`
   - **Rule 2 (`GEOFENCE_EXIT`):** Triggered whenever `geofence_status == "OUTSIDE"` (whether armed or disarmed).
     - Message: `"Vehicle is outside the configured geofence."`
3. **Why Suspicious Activity, Not Confirmed Theft?** Alerts only show that a rule was broken (which could also happen due to authorized towing, GPS drift, or forgetting to disarm).
4. **Local Simulation Disclosure:** All alerts are returned as local Python dictionaries only — no SMS, email, phone notification, or real security/immobilization hardware is connected.

| Return Field | Type | Description |
| :--- | :--- | :--- |
| `security_status` | `str` | `"ARMED"` or `"DISARMED"` |
| `alert_status` | `str` | `"ALERT"` if `alert_count > 0`, else `"NORMAL"` |
| `alert_count` | `int` | Number of generated alerts (`0`, `1`, or `2`) |
| `alerts` | `list[dict]` | List of `{"alert_type", "message", "timestamp"}` entries using the reading's timestamp |

---

## Local CSV Tracking History (Phase 6)

`data_manager.py` saves combined vehicle tracking snapshots to `data/vehicle_tracking_history.csv` (local storage only — no cloud synchronization or external database).

### 12-Column CSV Schema
`timestamp`, `latitude`, `longitude`, `speed`, `movement_status`, `geofence_status`, `distance_from_center_km`, `geofence_radius_km`, `security_status`, `alert_status`, `alert_count`, `alert_types`

- **Append-Only Writes (`save_tracking_record`):** Validates all 12 fields first, creates parent folders and the CSV file if missing, writes the header row only for a new/empty file, and appends new rows without overwriting existing history. Multiple alert types are formatted as a readable comma-separated string (e.g., `"UNEXPECTED_MOVEMENT, GEOFENCE_EXIT"`), or `""` when there are no alerts.
- **Read-Only Loads (`load_tracking_history`):** Returns `[]` if the file is missing or empty; otherwise returns a list of dictionaries with string values without modifying the CSV file.

### Example: Combining Module Outputs into One Tracking Record
```python
from vehicle_tracking.vehicle_monitor import create_vehicle_reading
from vehicle_tracking.geofence import create_geofence, check_geofence
from vehicle_tracking.theft_detector import evaluate_vehicle_security
from vehicle_tracking.data_manager import save_tracking_record, load_tracking_history

reading = create_vehicle_reading("2026-12-17T10:35:00+00:00", 18.5504, 73.8567, 58.5)
geofence = create_geofence(18.5204, 73.8567, 2.0)
gf_result = check_geofence(reading, geofence)
security = evaluate_vehicle_security(reading, gf_result, security_armed=True)

record = {
    **reading,
    **gf_result,
    "security_status": security["security_status"],
    "alert_status": security["alert_status"],
    "alert_count": security["alert_count"],
    "alert_types": [alert["alert_type"] for alert in security["alerts"]],
}

save_tracking_record(record)
history = load_tracking_history()
```

---

## Interactive Streamlit Dashboard (Phase 7)

Launch from the project root:

```powershell
streamlit run src/vehicle_tracking/app.py
```

### Dashboard Sections
1. **Heading & Description:** Identifies the application as a local Python-based vehicle tracking simulation (no physical vehicle connected).
2. **Simulation Controls:**
   - **Security Mode:** `ARMED` (default) or `DISARMED`, applied to the next generated update.
   - **Geofence Radius (km):** Configurable slider (`0.5–10.0 km`, default `2.0 km`) centered on Pune, Maharashtra (`18.5204, 73.8567`).
3. **Generate Vehicle Update Button:** Runs one simulated cycle (`generate_and_save_vehicle_update`) only on explicit click, appends exactly one row to `data/vehicle_tracking_history.csv`, and stores the latest result in `st.session_state["latest_update"]`.
4. **Current Vehicle Status:** Displays 8 metrics (Latitude, Longitude, GPS-Reported Speed, Movement Status, Geofence Status, Security Status, Alert Status, Number of Alerts).
5. **Security Alerts:** Displays simulated alerts (or a `NORMAL` banner when `alert_count == 0`), clearly labeled as simulated suspicious-activity alerts rather than confirmed theft.
6. **Vehicle Location Map & Route History (Phase 8):**
   - Uses `folium` and `streamlit-folium` (added to `requirements.txt`) to visualize **simulated GPS data** (not real vehicle locations).
   - **Map Center:** Centers on the latest vehicle location if available, otherwise defaults to Pune (`18.5204, 73.8567`).
   - **Geofence Circle:** Dashed blue `folium.Circle` at the configured center with `radius_km * 1000` metres.
   - **Historical Locations:** Validated rows from `load_tracking_history()` (malformed rows skipped safely without modifying the CSV; capped to the latest 500 records) rendered as `folium.CircleMarker` points with popups.
   - **Route History:** Valid historical points sorted by timestamp (oldest → newest) and connected with an orange `folium.PolyLine`. At least two valid locations are required to draw a route line; otherwise an informational message is shown.
   - **Latest Vehicle Marker:** Distinct car pin (`folium.Marker`, green when `INSIDE`, red when `OUTSIDE`) with full simulated telemetry popup.
7. **Vehicle Tracking History:** Loads `data/vehicle_tracking_history.csv` via `load_tracking_history()`, displays the total record count, and renders a Pandas DataFrame ordered newest-first with numeric columns converted for display without modifying the CSV file.
8. **Download Vehicle Tracking History (Phase 9):**
   - Placed directly after the **Vehicle Tracking History** section.
   - Calls `export_tracking_history_csv()` from `data_manager.py` to serialize all saved records in memory (`io.StringIO` + `csv.DictWriter`) preserving the exact 12-column order.
   - Provides a Streamlit `st.download_button` (`vehicle_tracking_history.csv`, MIME type `text/csv`) containing **all** saved records (not capped to the 500-point map display limit).
   - Displays a helpful informational message instead of a download button when the CSV file is missing or contains no records. Never modifies the original CSV or creates extra files on disk.

### Preventing Duplicate Writes & Path Reliability
- `HISTORY_FILE_PATH` is anchored to `Path(__file__).resolve().parents[2] / "data" / "vehicle_tracking_history.csv"`, independent of the terminal's working directory.
- `generate_and_save_vehicle_update()` executes strictly inside `if st.button("Generate Vehicle Update"):`, so initial page loads and normal widget reruns never append CSV records.

---

## Why a `src/` Layout?

Putting the package inside `src/vehicle_tracking/` rather than the project root is a Python best practice:
- It prevents accidental imports of uninstalled local scripts when running `pytest`.
- It keeps application code cleanly separated from `tests/`, `data/`, `screenshots/`, and documentation folders.

---

## Architectural Boundaries (What This Project Does NOT Include)

To keep the project beginner-friendly, safe, and self-contained:
- **No physical hardware or vehicle wiring** (no GPS dongles, relays, or ignition control).
- **No external databases or cloud services** (all persistence is local CSV).
- **No messaging brokers** (no MQTT or external IoT platforms).
