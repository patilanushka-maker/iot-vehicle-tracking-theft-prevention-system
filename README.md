# IoT-Based Vehicle Tracking and Theft Prevention System

A modular, Python-based software simulation of an IoT vehicle tracking and theft prevention platform. The project demonstrates end-to-end telemetry generation, movement analysis, circular geofencing, rule-based suspicious activity detection, local CSV persistence, interactive map visualization, and full-history CSV export through a Streamlit web dashboard.

> **Important Disclosure: Software Simulation Only**
> This project is a 100% local software simulation. GPS coordinates, vehicle speeds, geofence evaluations, map markers, and security alerts are generated in Python. There is no physical GPS hardware, actual vehicle connection, confirmed theft detection, external notification service (SMS, email, or push), ignition control, relay wiring, or vehicle immobilization.

---

## Executive Summary

Modern connected-vehicle and fleet security platforms rely on five core building blocks: location telemetry, movement analytics, spatial boundaries (geofences), automated alerting rules, and an operator dashboard. This project implements each of those layers in clean, well-tested Python without requiring specialized hardware, cloud subscriptions, or paid mapping APIs.

### Key Capabilities

- **Simulated GPS Telemetry:** Generates realistic latitude, longitude, speed (0 to 100 km/h), and ISO 8601 UTC timestamps around a configurable center in Pune, Maharashtra (default `18.5204, 73.8567`).
- **Vehicle Monitoring and Movement Analytics:** Classifies vehicle state as `PARKED` (0 km/h) or `MOVING` (> 0 km/h) and compares consecutive readings using the Haversine formula to compute great-circle distance (`distance_km`), elapsed time (`elapsed_seconds`), and derived average speed (`average_speed_kmh`).
- **Circular Geofencing:** Evaluates whether vehicle coordinates fall `INSIDE` or `OUTSIDE` a configurable circular safe zone (default 2.0 km radius, adjustable from 0.5 to 10.0 km in the dashboard).
- **Rule-Based Security Alerts:** Evaluates `ARMED` vs. `DISARMED` security modes alongside movement and geofence status to flag `UNEXPECTED_MOVEMENT` and `GEOFENCE_EXIT` as local simulated suspicious-activity alerts.
- **Local CSV Persistence and Full Export:** Appends validated 12-column tracking records to `data/vehicle_tracking_history.csv` using Python's built-in `csv` module and prepares complete in-memory CSV exports without modifying the source file.
- **Interactive Dashboard and Folium Map:** Provides live simulation controls, status metrics, simulated alert banners, an interactive Folium map with geofence circle and oldest-to-newest route history, a sortable history table, and a one-click CSV download button.
- **Automated Verification:** Covered by 196 deterministic Pytest unit tests validating normal flows, boundary conditions, malformed inputs, CSV integrity, map preparation, and export parity.

---

## System Architecture

The application follows a clean `src/` package layout where each operational responsibility is isolated into a reusable, testable module:

```text
User Action ("Generate Vehicle Update" in Streamlit)
  |
  v
gps_simulator.py      -> Generates simulated GPS reading (timestamp, lat, lon, speed)
  |
  v
vehicle_monitor.py    -> Validates telemetry, assigns PARKED/MOVING, computes Haversine movement
  |
  v
geofence.py           -> Evaluates distance from configured center vs. radius (INSIDE / OUTSIDE)
  |
  v
theft_detector.py     -> Applies ARMED/DISARMED + geofence rules (NORMAL / ALERT)
  |
  v
data_manager.py       -> Appends 12-column record to data/vehicle_tracking_history.csv
                         and prepares read-only in-memory CSV exports
  |
  v
app.py                -> Renders Streamlit controls, metrics, alerts, Folium map + route,
                         tracking history table, and CSV download button
```

### Key Technical Distinctions

- **GPS-Reported Speed vs. Calculated Average Speed:** `speed` in a single reading represents the instantaneous simulated speed, whereas `average_speed_kmh` in movement analysis is derived from Haversine distance divided by elapsed time between two consecutive readings.
- **Suspicious Activity vs. Confirmed Theft:** Rule triggers (`UNEXPECTED_MOVEMENT` when armed and moving; `GEOFENCE_EXIT` whenever outside the boundary) flag suspicious simulated activity for review and never claim confirmed theft.
- **Map Display Limit vs. Full CSV Export:** To keep browser rendering responsive, the Folium map plots up to the latest 500 valid historical records (safely skipping malformed rows without altering the CSV), while the CSV download always exports all saved records.

---

## Technology Stack

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| Core Language | Python 3.10+ | Simulation logic, validation, and data processing |
| Web Dashboard | Streamlit | Interactive controls, metrics, tables, and CSV downloads |
| Data Handling | Pandas and Python `csv` | Local 12-column CSV persistence and display formatting |
| Map Visualization | Folium and `streamlit-folium` | Interactive OpenStreetMap markers, geofence circle, and route PolyLine |
| Automated Testing | Pytest | 196 deterministic unit and integration tests |

---

## Project Structure

```text
IoT-Based Vehicle Tracking & Theft Prevention System/
├── src/
│   └── vehicle_tracking/
│       ├── __init__.py          # Package metadata and exports
│       ├── app.py               # Streamlit dashboard and Folium map visualization
│       ├── gps_simulator.py     # Synthetic GPS coordinate, speed, and timestamp generator
│       ├── vehicle_monitor.py   # Validation, PARKED/MOVING status, and Haversine tracking
│       ├── geofence.py          # Configurable circular geofence checks (INSIDE/OUTSIDE)
│       ├── theft_detector.py    # Local rule-based suspicious activity alert engine
│       └── data_manager.py      # Append-only CSV persistence and in-memory CSV export
├── tests/                       # 196 deterministic Pytest tests across 9 test files
├── data/                        # Local runtime CSV storage (vehicle_tracking_history.csv)
├── images/                      # Dashboard screenshots linked in this README
├── screenshots/                 # Additional portfolio media folder
├── technical-docs/              # Beginner-friendly technical guides
│   ├── 01-project-overview.md
│   ├── 02-system-architecture.md
│   └── 03-testing.md
├── docs/                        # Detailed engineering and phase validation logs
├── requirements.txt             # Minimal Python dependencies
├── .gitignore                   # Excluded caches, environments, secrets, and runtime CSV
├── LICENSE                      # MIT License
└── README.md                    # Project overview and setup guide
```

---

## Dashboard Screenshots

### 1. Dashboard Header and Simulation Controls
![Dashboard Header and Simulation Controls](images/P2%20Out%20S1.jpg)

### 2. Current Vehicle Status and Security Alerts
![Current Vehicle Status and Security Alerts](images/P2%20Out%20S2.jpg)

### 3. Vehicle Location Map and Route History
![Vehicle Location Map and Route History](images/P2%20Out%20S3.jpg)

### 4. Vehicle Tracking History Table and CSV Download
![Vehicle Tracking History Table and CSV Download](images/P2%20Out%20S4.jpg)

---

## Local Setup and Execution

### 1. Create and Activate a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Launch the Streamlit Dashboard

Run from the project root directory:

```bash
streamlit run src/vehicle_tracking/app.py
```

Open the local URL displayed in your terminal (typically `http://localhost:8501`). No CSV records are created automatically on startup; click **Generate Vehicle Update** to simulate a reading, update the status cards and map, and append one record to `data/vehicle_tracking_history.csv`.

### 4. Run the Automated Test Suite

**Windows (PowerShell):**
```powershell
$env:PYTHONPATH = "src"
pytest -v
```

**macOS / Linux:**
```bash
PYTHONPATH=src pytest -v
```

---

## Known Limitations

- **No Physical GPS Hardware:** All coordinates, speeds, and timestamps are generated in Python.
- **No Actual Vehicle Connection:** Operates as an offline/local software simulation.
- **No Real Theft Confirmation:** Rule-based alerts flag suspicious simulated conditions only.
- **No External Notifications:** No SMS, email, or push notification services are integrated.
- **No Ignition or Immobilization Control:** No hardware relays or vehicle control circuits exist.
- **Local CSV Storage Only:** History is saved to `data/vehicle_tracking_history.csv` without database or cloud synchronization.
- **Straight-Line Simulated Routes:** Map polylines connect independently sampled coordinates around Pune rather than road-snapped navigation paths, and background OpenStreetMap tiles require internet access in the browser.

---

## Documentation

- **Beginner-Friendly Guides (`technical-docs/`):**
  - [Project Overview](technical-docs/01-project-overview.md)
  - [System Architecture](technical-docs/02-system-architecture.md)
  - [Testing Strategy](technical-docs/03-testing.md)
- **Engineering and Validation Logs (`docs/`):**
  - [Documentation Index](docs/README.md)
  - [Architecture](docs/01-architecture.md)
  - [Data Flow](docs/02-data-flow.md)
  - [Modules Breakdown](docs/03-modules.md)
  - [Dataset, Rules, and Limitations](docs/04-dataset-and-model.md)
  - [Execution and Validation Log](docs/05-execution-and-validation-log.md)

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for full terms.
