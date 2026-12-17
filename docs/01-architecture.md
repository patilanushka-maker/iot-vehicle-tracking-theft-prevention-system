# 01 — System Architecture

> **Current Status:** Final (Phases 1–10 Complete) — All core simulation modules, interactive Streamlit + Folium dashboard, local CSV persistence/export, and 196 automated Pytest tests are implemented and audited.

## Architecture Style
- **Software-Only Local Simulation** using a Python `src/` package layout (`src/vehicle_tracking/`).
- **Technology Stack:** Python, Streamlit, Pandas, Folium, `streamlit-folium`, CSV (built-in `csv` module), Pytest.
- **Explicit Exclusions:** No physical GPS hardware, no actual vehicle connection, no ignition/relay/immobilization control, no external notifications (SMS/email/push), no databases, no MQTT, and no cloud services.

## Implemented Layers
1. **Simulation Layer (`gps_simulator.py`)** — Generates synthetic GPS coordinates around Pune, Maharashtra (`18.5204, 73.8567` default), speeds (`0–100 km/h`), and ISO 8601 UTC timestamps.
2. **Monitoring & Movement Layer (`vehicle_monitor.py`)** — Validates GPS inputs, classifies `PARKED`/`MOVING`, builds standardized 5-field readings, and computes Haversine distance, elapsed seconds, and calculated average speed between consecutive readings.
3. **Geofencing Layer (`geofence.py`)** — Defines configurable circular boundaries (default `2.0 km` around Pune) and evaluates `INSIDE`/`OUTSIDE` using Haversine distance.
4. **Security Rule Layer (`theft_detector.py`)** — Applies deterministic rule-based checks (`UNEXPECTED_MOVEMENT` when armed & moving; `GEOFENCE_EXIT` when outside) to produce local simulated suspicious-activity alerts.
5. **Local Storage & Export Layer (`data_manager.py`, `data/`)** — Validates, appends, loads, and prepares in-memory 12-column CSV exports from `data/vehicle_tracking_history.csv` using Python's built-in `csv` module.
6. **Presentation Layer (`app.py`)** — Streamlit dashboard (`streamlit run src/vehicle_tracking/app.py`) providing controls, status cards, simulated alerts, an interactive Folium map & route history (capped to latest 500 valid records), a Pandas history table, and a full-history CSV download button.
7. **Verification Layer (`tests/`)** — 196 deterministic Pytest tests across 8 test modules.
